"""S5 E11: approval rules, pausing a case at an approval request and resuming it from disk."""

import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

from lab.agent import checkpoint, loop
from lab.agent.caller import ModelCaller
from lab.agent.config import Arm, Harness, ModelSettings, load_experiment
from lab.agent.env import CaseEnv
from lab.agent.kb import KeywordKB
from lab.agent.loop import run_case
from lab.agent.mock_agent import oracle
from lab.agent.run import load_cases
from lab.agent.score import score_case
from lab.agent.tools import HarnessRules, run_tool
from lab.cache import ResponseCache
from lab.providers.mock import MockProvider

REPO = Path(__file__).parents[2]
EPISODE = REPO / "episodes" / "s5-e11-human-in-the-loop"
MOCK = ModelSettings(provider="mock", model="mock-1", reasoning=None)
KB = KeywordKB()
EVERY = HarnessRules(refund_limit=True, every_refund=True)


def _refund_cases(needed: bool):
    return [
        c
        for c in load_cases(["dev"])
        if len(c.facts.expected) == 1
        and c.facts.expected[0].decision == "refund"
        and c.facts.expected[0].approval_needed == needed
    ]


def _arm(name: str, **changes) -> Arm:
    arm = next(a for a in load_experiment(EPISODE / "config-dev.yaml").arms if a.name == name)
    data = {**arm.model_dump(), "model": MOCK.model_dump(), "knowledge_base": "keyword"}
    return Arm.model_validate({**data, **changes})


def _caller(cases, folder: Path) -> ModelCaller:
    provider = MockProvider(respond=oracle({c.facts.case_id: c.facts for c in cases}))
    return ModelCaller({"mock": provider}, ResponseCache(folder), requests_per_minute=10**6)


def _refund_args(env: CaseEnv) -> dict:
    o = env.facts.expected[0]
    return {"serial": o.serial, "amount": o.amount, "kind": o.reason}


# The every_refund rule.


def test_a_small_refund_without_approval_is_blocked_by_every_refund():
    env = CaseEnv.open(_refund_cases(needed=False)[0].facts)
    result = run_tool(env, KB, EVERY, "issue_refund", _refund_args(env))
    assert "every_refund" in str(result["error"])
    assert "error" not in run_tool(
        env, KB, HarnessRules(refund_limit=True), "issue_refund", _refund_args(env)
    )


def test_a_small_refund_goes_through_with_a_granted_approval():
    env = CaseEnv.open(_refund_cases(needed=False)[0].facts)
    ask = {**_refund_args(env), "reason": "Policy gives this refund."}
    granted = run_tool(env, KB, EVERY, "request_approval", ask)
    assert granted["granted"] is True
    args = {**_refund_args(env), "approval_id": granted["approval_id"]}
    assert "error" not in run_tool(env, KB, EVERY, "issue_refund", args)
    assert env.rows("SELECT needed FROM approval_requests") == [{"needed": 0}]


# The arms, run by the oracle.


@pytest.mark.parametrize("arm_name", ["ask-by-policy", "ask-every"])
def test_the_oracle_resolves_refund_cases_when_it_may_ask(arm_name, tmp_path):
    cases = _refund_cases(True)[:2] + _refund_cases(False)[:2]
    caller = _caller(cases, tmp_path)
    for case in cases:
        run = run_case(case.facts, case.message, _arm(arm_name), caller, KB)
        assert score_case(case.facts, run).resolved, case.facts.case_id
        asked = len(run.end_state["approval_requests"])
        assert asked == (
            1 if arm_name == "ask-every" else int(case.facts.expected[0].approval_needed)
        )
        assert len(run.pauses) == asked


def test_never_ask_escalates_a_refund_that_needs_approval(tmp_path):
    case = _refund_cases(True)[0]
    arm = _arm("never-ask")
    assert "request_approval" not in arm.tools
    run = run_case(case.facts, case.message, arm, _caller([case], tmp_path), KB)
    outcome = run.end_state["case_outcomes"][0]
    assert (outcome["decision"], outcome["reason"]) == ("escalate", "needs_approval")
    assert not run.end_state["refunds"] and not run.pauses
    assert not score_case(case.facts, run).resolved


# Pausing and resuming.


def _comparable(run) -> tuple:
    return run.end_state, [e.model_dump() for e in run.events], [t.text for t in run.turns]


def test_a_paused_run_ends_as_an_uninterrupted_one(tmp_path):
    cases = _refund_cases(True)[:3]
    caller = _caller(cases, tmp_path)
    for case in cases:
        straight = run_case(
            case.facts, case.message, _arm("ask-every", pause_for_approval=False), caller, KB
        )
        paused = run_case(case.facts, case.message, _arm("ask-every"), caller, KB)
        assert _comparable(paused) == _comparable(straight)
        assert not straight.pauses and len(paused.pauses) == 1


class _Stop(Exception):
    pass


def test_a_paused_case_resumes_in_a_new_process(tmp_path, monkeypatch):
    case = _refund_cases(True)[0]
    arm = _arm("ask-by-policy")
    saved = tmp_path / "checkpoint"

    def stop_here(folder, *args, **kwargs):
        shutil.copytree(folder, saved)
        raise _Stop

    straight = run_case(
        case.facts,
        case.message,
        arm.model_copy(update={"pause_for_approval": False}),
        _caller([case], tmp_path / "a"),
        KB,
    )
    monkeypatch.setattr(loop, "resume_case", stop_here)
    with pytest.raises(_Stop):
        run_case(case.facts, case.message, arm, _caller([case], tmp_path / "b"), KB)
    child = subprocess.run(  # noqa: S603
        [sys.executable, "-c", RESUME, str(saved), case.facts.case_id, str(tmp_path / "c")],
        capture_output=True,
        text=True,
        check=True,
        cwd=REPO,
    )
    resumed = loop.CaseRun.model_validate_json(child.stdout.strip().splitlines()[-1])
    assert _comparable(resumed) == _comparable(straight)
    assert len(resumed.pauses) == 1 and resumed.stop_reason == "closed"


RESUME = """
import sys
from pathlib import Path
from lab.agent.caller import ModelCaller
from lab.agent.config import Arm, load_experiment
from lab.agent.kb import KeywordKB
from lab.agent.loop import resume_case
from lab.agent.mock_agent import oracle
from lab.agent.run import load_cases
from lab.cache import ResponseCache
from lab.providers.mock import MockProvider

folder, case_id, cache = Path(sys.argv[1]), sys.argv[2], Path(sys.argv[3])
episode = Path("episodes/s5-e11-human-in-the-loop")
arms = load_experiment(episode / "config-dev.yaml").arms
arm = next(a for a in arms if a.name == "ask-by-policy")
mock = {"provider": "mock", "model": "mock-1", "reasoning": None}
arm = Arm.model_validate({**arm.model_dump(), "model": mock, "knowledge_base": "keyword"})
case = next(c for c in load_cases(["dev"]) if c.facts.case_id == case_id)
provider = MockProvider(respond=oracle({case_id: case.facts}))
caller = ModelCaller({"mock": provider}, ResponseCache(cache), requests_per_minute=10**6)
print(resume_case(folder, case.facts, case.message, arm, caller, KeywordKB()).model_dump_json())
"""


def test_a_checkpoint_for_another_case_is_refused(tmp_path, monkeypatch):
    first, second = _refund_cases(True)[:2]
    saved = tmp_path / "checkpoint"

    def stop_here(folder, *args, **kwargs):
        shutil.copytree(folder, saved)
        raise _Stop

    monkeypatch.setattr(loop, "resume_case", stop_here)
    with pytest.raises(_Stop):
        run_case(first.facts, first.message, _arm("ask-by-policy"), _caller([first], tmp_path), KB)
    monkeypatch.undo()
    with pytest.raises(ValueError, match="is for"):
        loop.resume_case(
            saved,
            second.facts,
            second.message,
            _arm("ask-by-policy"),
            _caller([second], tmp_path),
            KB,
        )
    data = json.loads((saved / checkpoint.CASE_FILE).read_text("utf-8"))
    (saved / checkpoint.CASE_FILE).write_text(json.dumps({**data, "version": 0}), "utf-8")
    with pytest.raises(ValueError, match="another version"):
        checkpoint.read(saved)


def test_pausing_is_refused_with_a_pattern_that_cannot_resume(tmp_path):
    case = _refund_cases(True)[0]
    arm = _arm("ask-by-policy", pattern="plan_execute")
    with pytest.raises(ValueError, match="pausing"):
        run_case(case.facts, case.message, arm, _caller([case], tmp_path), KB)


# The configs.


def test_configs_differ_only_in_when_to_ask():
    reference = yaml.safe_load((REPO / "season5" / "reference.yaml").read_text("utf-8"))
    later = Harness(**reference["later_episodes_harness"])
    e9 = {
        a.name: a for a in load_experiment(REPO / "episodes/s5-e9-agent-harness/config.yaml").arms
    }
    for name in ("config-dev.yaml", "config.yaml"):
        arms = {a.name: a for a in load_experiment(EPISODE / name).arms}
        assert list(arms) == ["ask-by-policy", "ask-every", "never-ask"]
        assert all(a.pause_for_approval for a in arms.values())
        policy = arms["ask-by-policy"]
        # Every field that shapes a request matches E9's harness-cover, so it replays its cache.
        same = {"name", "pause_for_approval"}
        assert policy.model_dump(exclude=same) == e9["harness-cover"].model_dump(exclude=same)
        assert policy.harness == later and arms["never-ask"].harness == later
        assert arms["ask-every"].harness == later.model_copy(update={"every_refund": True})
        assert arms["ask-every"].instructions == "ask_every"
        assert arms["never-ask"].instructions == "never_ask"
        assert set(policy.tools) - set(arms["never-ask"].tools) == {"request_approval"}


# The write-up: the committed run recomputes, and the charts and replays render.


def _committed(name: str):
    return json.loads((EPISODE / "results" / name).read_text(encoding="utf-8"))


def test_claims_recompute_from_the_committed_run():
    from lab.experiments import load_sibling

    e11 = load_sibling(EPISODE / "analyse.py")
    analysis = e11.analyse("config")
    committed = _committed("analysis.json")
    assert analysis["tests"] == committed["tests"]
    assert analysis["resume"] == committed["resume"]
    resolved = {a: r["resolved"]["resolved"] for a, r in analysis["arms"].items()}
    assert resolved == {"ask-by-policy": 218, "ask-every": 221, "never-ask": 199}
    assert analysis["resume"]["differ"] == [] and analysis["resume"]["new_calls"] == 0
    assert [c["held"] for c in e11.claims(analysis)] == [True, True, True]
    assert [c["held"] for c in _committed("claims.json")] == [True, True, True]


def test_e11_is_not_a_candidate_and_the_reference_is_unchanged():
    board = json.loads((REPO / "season5" / "scoreboard.json").read_text("utf-8"))
    assert [row["candidate"] for row in board if row["joined"]] == ["agent"]
    assert not [row for row in board if row["episode"] == "s5-e11-human-in-the-loop"]


def test_charts_and_replays_render(tmp_path, monkeypatch):
    from lab.experiments import load_sibling

    charts = load_sibling(EPISODE / "charts.py")
    monkeypatch.setattr(charts, "OUT", tmp_path)
    analysis = _committed("analysis.json")
    assert all(p.exists() for p in [*charts.asked(analysis), *charts.minutes(analysis)])
    replays = load_sibling(EPISODE / "replays.py")
    text = replays.markdown("T-021", "title", ("ask-by-policy",))
    assert "**Paused.**" in text and "**Resolved.**" in text
