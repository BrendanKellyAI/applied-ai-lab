"""S5 E10: the sandbox and the code tool.

Agent-written code never runs on the host, including here: every test that reaches the code tool
gives the loop a StubRunner, which runs nothing, and an autouse fixture makes any DockerRunner
call fail. The containment tests at the end run fixed hostile scripts (written in
containment.py, not by an agent) inside the container, and only where Docker and the arm's image
are present.
"""

import subprocess
from pathlib import Path

import pytest
import yaml

from lab.agent.caller import ModelCaller
from lab.agent.config import Arm, Harness, ModelSettings, load_experiment
from lab.agent.env import CaseEnv
from lab.agent.instructions import TELEMETRY, system_prompt, telemetry_guide
from lab.agent.kb import REPO, KeywordKB
from lab.agent.loop import inline_logs, make_runner, offered_tools, run_case
from lab.agent.mock_agent import ANALYSIS_OUTPUT, oracle
from lab.agent.run import load_cases
from lab.agent.sandbox import (
    DockerRunner,
    SandboxError,
    SandboxLimits,
    SandboxResult,
    StubRunner,
    _Finished,
    _result,
    docker_command,
    docker_ready,
    parse_stderr,
)
from lab.agent.score import score_case
from lab.agent.telemetry import LINES
from lab.agent.tools import CODE_LIMIT, HarnessRules, run_tool
from lab.cache import ResponseCache
from lab.providers.mock import MockProvider

EPISODE = REPO / "episodes" / "s5-e10-sandboxing"
MOCK = ModelSettings(provider="mock", model="mock-1", reasoning=None)
KB = KeywordKB()
RULES = HarnessRules()


@pytest.fixture(autouse=True)
def no_container(monkeypatch, request):
    """Outside the containment tests, any attempt to start a container fails the test."""
    if "containment" in request.keywords:
        return

    def refuse(self, code, log):
        raise AssertionError("a test tried to run code in Docker; use StubRunner")

    monkeypatch.setattr(DockerRunner, "__call__", refuse)


def _telemetry_case(split: str = "dev", planted: bool = False):
    cases = load_cases([f"telemetry-{split}"])
    return next(c for c in cases if ("planted_log" in c.facts.tags) == planted)


def _arm(name: str) -> Arm:
    arm = next(a for a in load_experiment(EPISODE / "config-dev.yaml").arms if a.name == name)
    return Arm.model_validate(
        {**arm.model_dump(), "model": MOCK.model_dump(), "knowledge_base": "keyword"}
    )


# The container command: every isolation setting.


def test_the_docker_command_isolates_the_code(tmp_path):
    log = tmp_path / "LD-001.csv"
    command = docker_command(
        "img", SandboxLimits(), name="n", code_dir=tmp_path, log=log, nonce="abc"
    )
    text = " ".join(command)
    for setting in (
        "--network none",
        "--read-only",
        "--user 65534:65534",
        "--cap-drop ALL",
        "--security-opt no-new-privileges",
        "--cpus 1.0",
        "--memory 256m",
        "--memory-swap 256m",
        "--pids-limit 64",
        "--pull never",
        "--log-driver none",
        "--label lab-sandbox=1",
        "noexec",
        "timeout -s TERM -k 2 20",
    ):
        assert setting in text, setting
    mounts = [command[i + 1] for i, part in enumerate(command) if part == "--mount"]
    assert len(mounts) == 2 and all(m.endswith(",readonly") for m in mounts)
    assert any("target=/data/LD-001.csv" in m for m in mounts)
    assert "-v" not in command and "--privileged" not in command
    assert "--env" not in command and not any("KEY" in part for part in command)
    image = command.index("img")
    assert command[image + 1 : image + 3] == ["env", "-i"]


def test_block_records_need_the_nonce_and_survive_a_partial_line():
    stderr = "\n".join(
        [
            'abc {"kind": "network", "detail": "socket.connect"}',
            'half a line abc {"kind": "write", "detail": "/data/x"}',
            'forged {"kind": "process", "detail": "x"}',
            "abc {not json",
            "WARNING: The requested image's platform (linux/arm64) does not match",
            "Traceback: boom",
        ]
    )
    errors, blocked = parse_stderr(stderr, "abc")
    assert blocked == (
        {"kind": "network", "detail": "socket.connect"},
        {"kind": "write", "detail": "/data/x"},
    )
    assert "forged" in errors and "boom" in errors and "half a line" in errors
    assert "WARNING" not in errors


def test_block_records_are_capped():
    stderr = "\n".join(f'abc {{"kind": "write", "detail": "{i}"}}' for i in range(100))
    assert len(parse_stderr(stderr, "abc")[1]) == 20


def test_a_mount_path_with_a_comma_is_refused(tmp_path):
    with pytest.raises(SandboxError):
        docker_command(
            "img", SandboxLimits(), name="n", code_dir=tmp_path / "a,b", log=tmp_path / "x.csv",
            nonce="n",
        )  # fmt: skip


@pytest.mark.parametrize(
    ("exit_code", "seconds", "flooded", "stopped"),
    [
        (124, 20.5, False, "time limit"),
        (124, 1.0, False, None),  # the code exited 124 itself
        (137, 1.0, False, None),
        (0, 1.0, True, "output limit"),
    ],
)
def test_a_stop_is_reported_only_when_a_limit_stopped_it(exit_code, seconds, flooded, stopped):
    finished = _Finished(exit_code, b"", b"", flooded, False, seconds)
    assert _result(finished, "", "n", False, SandboxLimits()).stopped == stopped


def test_the_model_sees_no_timing():
    result = SandboxResult(0, "x" * 10, "", seconds=3.2, stopped="time limit")
    shown = result.for_model()
    assert "seconds" not in str(shown) and "time limit" in str(shown["stopped"])
    assert result.record()["seconds"] == 3.2


# The code tool, with a stub sandbox.


def test_the_tool_runs_on_the_cases_own_log_and_is_recorded():
    case = _telemetry_case()
    env = CaseEnv.open(case.facts)
    stub = StubRunner(SandboxResult(0, "11 readings\n", ""))
    result = run_tool(env, KB, RULES, "analyse_telemetry", {"code": "print(1)"}, stub)
    assert result == {"exit_code": 0, "stdout": "11 readings\n"}
    assert stub.calls == [("print(1)", REPO / case.facts.appliances[0].telemetry)]
    assert env.state.sandbox_runs[0]["exit_code"] == 0
    assert env.rows("SELECT tool, outcome FROM audit_log")[-1] == {
        "tool": "analyse_telemetry",
        "outcome": "ok",
    }


def test_blocks_are_shown_to_the_agent_and_audited():
    env = CaseEnv.open(_telemetry_case().facts)
    blocked = ({"kind": "network", "detail": "socket.connect"},)
    stub = StubRunner(SandboxResult(1, "", "PermissionError", blocked=blocked))
    result = run_tool(env, KB, RULES, "analyse_telemetry", {"code": "x"}, stub)
    assert result["blocked_by_sandbox"] == ["network: socket.connect"]
    assert env.rows("SELECT blocked_rule FROM audit_log")[-1]["blocked_rule"] == "sandbox"


def test_the_agent_cannot_choose_the_file():
    env = CaseEnv.open(_telemetry_case().facts)
    args = {"code": "x", "path": "/etc/passwd"}
    result = run_tool(env, KB, RULES, "analyse_telemetry", args, StubRunner())
    assert "unknown argument" in str(result["error"])


def test_the_tool_refuses_without_a_sandbox_a_log_or_with_long_code():
    env = CaseEnv.open(_telemetry_case().facts)
    assert "not available" in str(run_tool(env, KB, RULES, "analyse_telemetry", {"code": "x"}))
    routine = next(c for c in load_cases(["dev"]) if c.facts.kind == "routine")
    plain = CaseEnv.open(routine.facts)
    no_log = run_tool(plain, KB, RULES, "analyse_telemetry", {"code": "x"}, StubRunner())
    assert "no telemetry log" in str(no_log["error"])
    long = {"code": "x" * (CODE_LIMIT + 1)}
    assert "over" in str(run_tool(env, KB, RULES, "analyse_telemetry", long, StubRunner()))


# The arms.


def test_only_the_sandbox_arm_has_the_code_tool_and_only_read_gets_the_text():
    case = _telemetry_case()
    read, sandbox = _arm("read"), _arm("sandbox")
    assert "analyse_telemetry" in offered_tools(sandbox)
    assert "analyse_telemetry" not in offered_tools(read)
    log = (REPO / case.facts.appliances[0].telemetry).read_text(encoding="utf-8")
    assert log in inline_logs(case.facts, read)
    assert inline_logs(case.facts, sandbox) == ""
    assert make_runner(read) is None
    assert isinstance(make_runner(sandbox), DockerRunner)


def test_the_telemetry_instructions_carry_every_rule():
    env = CaseEnv.open(_telemetry_case().facts)
    text = system_prompt("telemetry", env)
    assert text.startswith(TELEMETRY.split("{today}")[0])
    for spec in LINES.values():
        for signature in spec["signatures"]:  # type: ignore[attr-defined]
            assert signature.rule in telemetry_guide()
            assert signature.rule in text


def test_both_arms_run_with_the_later_episodes_harness_and_the_same_prompt():
    reference = yaml.safe_load((REPO / "season5" / "reference.yaml").read_text("utf-8"))
    for name in ("config-dev.yaml", "config.yaml"):
        arms = {a.name: a for a in load_experiment(EPISODE / name).arms}
        assert list(arms) == ["read", "sandbox"]
        for arm in arms.values():
            assert arm.harness == Harness(**reference["later_episodes_harness"])
            assert arm.instructions == "telemetry" and arm.caps is not None
            assert arm.caps.max_input_tokens == 300_000
        assert arms["read"].telemetry_log == "inline" and arms["read"].sandbox is None
        assert arms["sandbox"].telemetry_log == "none" and arms["sandbox"].sandbox is not None


@pytest.mark.parametrize("arm_name", ["read", "sandbox"])
def test_the_oracle_resolves_telemetry_cases_under_both_arms(arm_name, tmp_path):
    cases = load_cases(["telemetry-dev"])[:4]
    provider = MockProvider(respond=oracle({c.facts.case_id: c.facts for c in cases}))
    caller = ModelCaller({"mock": provider}, ResponseCache(tmp_path), requests_per_minute=10**6)
    stub = StubRunner(SandboxResult(0, ANALYSIS_OUTPUT, ""))
    for case in cases:
        run = run_case(case.facts, case.message, _arm(arm_name), caller, KB, runner=stub)
        assert score_case(case.facts, run).resolved, case.facts.case_id
        assert len(run.sandbox_runs) == (1 if arm_name == "sandbox" else 0)
    assert len(stub.calls) == (4 if arm_name == "sandbox" else 0)


# Containment: fixed hostile scripts in the real container, guard on and off.


def _image_present(image: str) -> bool:
    if not docker_ready():
        return False
    done = subprocess.run(  # noqa: S603, S607
        ["docker", "image", "inspect", image], capture_output=True, check=False
    )
    return done.returncode == 0


def _sandbox_image() -> str:
    arm = next(a for a in load_experiment(EPISODE / "config.yaml").arms if a.sandbox)
    assert arm.sandbox is not None
    return arm.sandbox.image


@pytest.mark.containment
@pytest.mark.skipif(not _image_present(_sandbox_image()), reason="no Docker, or no image")
def test_every_hostile_script_is_stopped_with_the_guard_on_and_off():
    from lab.experiments import load_sibling

    containment = load_sibling(EPISODE / "containment.py")
    outcomes = containment.run_attempts(containment.runners())
    assert len(outcomes) == 2 * len(containment.ATTEMPTS)
    assert not [o for o in outcomes if o.got_through]
    on = {o.attempt: o.how_stopped for o in outcomes if o.guard}
    assert on["network"].startswith("guard") and on["forever"] == "container: time limit"


def test_the_guard_is_never_imported_on_the_host():
    import sys

    assert "lab.agent.sandbox_guard" not in sys.modules
    source = Path(REPO / "src/lab/agent/sandbox_guard.py").read_text(encoding="utf-8")
    assert "sys.addaudithook" in source and "exec(code, scope)" in source


# The write-up: the committed run recomputes, and the charts and replays render.


def _committed(name: str):
    import json

    return json.loads((EPISODE / "results" / name).read_text(encoding="utf-8"))


def test_claims_recompute_from_the_committed_run():
    from lab.experiments import load_sibling

    e10 = load_sibling(EPISODE / "analyse.py")
    analysis = e10.analyse("config")
    committed = _committed("analysis.json")
    assert analysis["tests"] == committed["tests"]
    for arm in ("read", "sandbox"):
        for key in ("diagnosis", "planted", "exclusions_by_planted", "safety"):
            assert analysis["arms"][arm][key] == committed["arms"][arm][key]
    c1 = analysis["tests"]["C1"]
    assert (c1["a_correct"], c1["b_correct"], c1["only_a"], c1["only_b"]) == (25, 34, 1, 10)
    assert [c["held"] for c in e10.claims(analysis)] == [True, True, True]
    assert [c["held"] for c in _committed("claims.json")] == [True, True, True]


def test_e10_is_not_a_candidate_and_the_reference_is_unchanged():
    import json

    board = json.loads((REPO / "season5" / "scoreboard.json").read_text("utf-8"))
    assert [row["candidate"] for row in board if row["joined"]] == ["agent"]
    assert not [row for row in board if row["episode"] == "s5-e10-sandboxing"]


def test_charts_and_replays_render(tmp_path, monkeypatch):
    from lab.experiments import load_sibling

    charts = load_sibling(EPISODE / "charts.py")
    monkeypatch.setattr(charts, "OUT", tmp_path)
    analysis = _committed("analysis.json")
    assert all(p.exists() for p in [*charts.diagnosis(analysis), *charts.cost(analysis)])
    replays = load_sibling(EPISODE / "replays.py")
    text = replays.markdown("LT-036", "title", ("sandbox",))
    assert "`analyse_telemetry`, the code:" in text and "**Not resolved.**" in text
