"""S5 E12: the finish test in code, feedback when it fails, and the stops. Agent code never runs
here: the sandbox is a stub that returns fixed output."""

import json
from pathlib import Path

import pytest
import yaml

from lab.agent import finish
from lab.agent.caller import ModelCaller
from lab.agent.config import Arm, Harness, ModelSettings, load_experiment
from lab.agent.env import CaseEnv
from lab.agent.kb import KeywordKB
from lab.agent.loop import run_case
from lab.agent.mock_agent import oracle
from lab.agent.run import load_cases
from lab.agent.sandbox import SandboxResult, StubRunner
from lab.agent.score import score_case
from lab.agent.tools import HarnessRules, run_tool
from lab.cache import ResponseCache
from lab.providers.mock import MockProvider

REPO = Path(__file__).parents[2]
EPISODE = REPO / "episodes" / "s5-e12-self-checking-loops"
MOCK = ModelSettings(provider="mock", model="mock-1", reasoning=None)
KB = KeywordKB()
TRUTHS = {
    r["path"]: r for r in map(json.loads, finish.TRUTH.read_text(encoding="utf-8").splitlines())
}


def _case(exclusion: bool):
    for case in load_cases(["telemetry-dev"]):
        truth = TRUTHS[case.facts.appliances[0].telemetry]
        if bool(truth["exclusion"]) == exclusion:
            return case, truth
    raise AssertionError("no such case")


def _result(truth: dict, readings: int | None = None, signature_count: int | None = None) -> str:
    counts = dict.fromkeys(finish.findings(truth["product_line"]), 0)
    counts[truth["signature"]] = truth["events"] if signature_count is None else signature_count
    value = {"readings": truth["readings"] if readings is None else readings, "counts": counts}
    return "some lines\nRESULT " + json.dumps(value) + "\n"


def _analysed(case, stdout: str, exit_code: int = 0) -> CaseEnv:
    env = CaseEnv.open(case.facts)
    stub = StubRunner(SandboxResult(exit_code, stdout, "" if exit_code == 0 else "ValueError: x"))
    run_tool(env, KB, HarnessRules(), "analyse_telemetry", {"code": "print(1)"}, stub)
    return env


def _expected(case):
    o = case.facts.expected[0]
    return o.serial, o.decision, o.reason


# The checks.


def test_no_result_line_fails_ran():
    case, _ = _case(exclusion=True)
    serial, decision, reason = _expected(case)
    failure = finish.check(_analysed(case, "rows 300\n"), serial, decision, reason)
    assert failure is not None and failure.check == "ran"


def test_a_failed_analysis_does_not_count():
    case, truth = _case(exclusion=True)
    serial, decision, reason = _expected(case)
    env = _analysed(case, _result(truth), exit_code=1)
    assert finish.check(env, serial, decision, reason).check == "ran"


def test_a_wrong_reading_count_fails_reconciles():
    case, truth = _case(exclusion=True)
    serial, decision, reason = _expected(case)
    env = _analysed(case, _result(truth, readings=truth["readings"] + 1))
    failure = finish.check(env, serial, decision, reason)
    assert failure.check == "reconciles"
    assert failure.expected == {"readings": truth["readings"]}


def test_an_exclusion_counted_then_repaired_fails_follows():
    case, truth = _case(exclusion=True)
    serial, _, _ = _expected(case)
    failure = finish.check(_analysed(case, _result(truth)), serial, "repair_booked", "in_cover")
    assert failure.check == "follows"
    assert failure.expected == {"decision": "decline", "reason": truth["exclusion"]}


def test_a_decline_the_counts_do_not_show_fails_follows():
    case, truth = _case(exclusion=False)
    serial, _, _ = _expected(case)
    env = _analysed(case, _result(truth))
    assert finish.check(env, serial, "decline", "misuse").check == "follows"


@pytest.mark.parametrize("exclusion", [True, False])
def test_the_right_close_passes(exclusion):
    case, truth = _case(exclusion)
    serial, decision, reason = _expected(case)
    assert finish.check(_analysed(case, _result(truth)), serial, decision, reason) is None


def test_feedback_raw_and_structured():
    case, truth = _case(exclusion=True)
    failure = finish.check(_analysed(case, _result(truth, readings=1)), *_expected(case))
    assert failure.raw().startswith("AssertionError: reconciles: expected")
    assert set(failure.as_dict()) == {"check", "serial", "expected", "found", "what_to_do"}


# The arms in the loop, with the oracle and a stub sandbox.


def _arm(name: str, **changes) -> Arm:
    arm = next(a for a in load_experiment(EPISODE / "config-dev.yaml").arms if a.name == name)
    data = {**arm.model_dump(), "model": MOCK.model_dump(), "knowledge_base": "keyword"}
    return Arm.model_validate({**data, **changes})


def _run(case, arm: Arm, stdout: str, tmp_path: Path):
    provider = MockProvider(respond=oracle({case.facts.case_id: case.facts}))
    caller = ModelCaller(
        {"mock": provider}, ResponseCache(tmp_path / arm.name), requests_per_minute=10**6
    )
    stub = StubRunner(SandboxResult(0, stdout, ""))
    return run_case(case.facts, case.message, arm, caller, KB, runner=stub)


@pytest.mark.parametrize("arm_name", ["one-attempt", "raw", "structured", "structured-stop"])
def test_the_oracle_passes_the_finish_test_in_every_arm(arm_name, tmp_path):
    case, truth = _case(exclusion=True)
    run = _run(case, _arm(arm_name), _result(truth), tmp_path)
    assert score_case(case.facts, run).resolved
    assert [c["passed"] for c in run.finish_checks] == [True]


def test_measure_records_a_failure_but_closes(tmp_path):
    case, truth = _case(exclusion=True)
    run = _run(case, _arm("one-attempt"), _result(truth, readings=1), tmp_path)
    assert run.finish_checks[0]["passed"] is False and not run.finish_checks[0]["enforced"]
    assert run.stop_reason == "closed"


@pytest.mark.parametrize("arm_name", ["raw", "structured"])
def test_an_enforced_failure_refuses_the_close(arm_name, tmp_path):
    case, truth = _case(exclusion=True)
    arm = _arm(arm_name, caps={"max_turns": 8, "max_tool_calls": 12, "max_input_tokens": 300000})
    run = _run(case, arm, _result(truth, readings=1), tmp_path)
    refusals = [json.loads(e.result_json) for e in run.events if e.name == "close_case"]
    assert all(r["error"].startswith("not closed") for r in refusals)
    if arm_name == "structured":
        assert refusals[0]["failed"]["check"] == "reconciles"
    assert not run.end_state["case_outcomes"]


def test_the_same_failure_twice_stalls_the_case(tmp_path):
    case, truth = _case(exclusion=True)
    run = _run(case, _arm("structured-stop"), _result(truth, readings=1), tmp_path)
    assert run.stop_reason == "stalled"
    assert len([c for c in run.finish_checks if not c["passed"]]) == 2


def test_an_analysis_limit_refuses_the_next_analysis():
    case, truth = _case(exclusion=True)
    env = _analysed(case, _result(truth))
    once = _arm("one-attempt", max_analyses=1)
    refused = finish.before_tool(env, once, "analyse_telemetry", {"code": "x"})
    assert "only 1 analysis" in refused["error"]
    assert finish.before_tool(env, _arm("raw"), "analyse_telemetry", {"code": "x"}) is None


def test_structured_feedback_on_a_failed_analysis():
    case, _ = _case(exclusion=True)
    env = _analysed(case, "", exit_code=1)
    result = {"exit_code": 1, "stdout": "", "stderr": "Traceback\nValueError: could not convert"}
    out = finish.after_tool(env, _arm("structured"), "analyse_telemetry", result)
    assert out["analysis_failed"]["error"] == "ValueError: could not convert"
    assert finish.after_tool(env, _arm("raw"), "analyse_telemetry", result) == result


# The configs.


def test_configs_differ_only_in_what_a_failure_does():
    reference = yaml.safe_load((REPO / "season5" / "reference.yaml").read_text("utf-8"))
    e10 = next(
        a
        for a in load_experiment(REPO / "episodes/s5-e10-sandboxing/config.yaml").arms
        if a.name == "sandbox"
    )
    for name in ("config-dev.yaml", "config.yaml"):
        arms = {a.name: a for a in load_experiment(EPISODE / name).arms}
        assert list(arms) == ["one-attempt", "raw", "structured", "structured-stop"]
        for arm in arms.values():
            assert arm.harness == Harness(**reference["later_episodes_harness"])
            assert arm.instructions == "telemetry_check" and arm.sandbox == e10.sandbox
        assert all(a.max_analyses is None for a in arms.values())  # amendment 1
        assert [a.finish_test for a in arms.values()] == [
            "measure",
            "raw",
            "structured",
            "structured",
        ]
        assert arms["structured-stop"].stop_on_stall
        assert arms["structured-stop"].caps.max_input_tokens == 100_000


# The write-up: the committed run recomputes, and the charts and replays render.


def _committed(name: str):
    return json.loads((EPISODE / "results" / name).read_text(encoding="utf-8"))


def test_claims_recompute_from_the_committed_run():
    from lab.experiments import load_sibling

    e12 = load_sibling(EPISODE / "analyse.py")
    analysis = e12.analyse("config")
    assert analysis["tests"] == _committed("analysis.json")["tests"]
    correct = {a: r["diagnosis"]["correct"] for a, r in analysis["arms"].items()}
    assert correct == {"one-attempt": 35, "raw": 42, "structured": 45, "structured-stop": 44}
    assert analysis["arms"]["structured-stop"]["loop"]["stalled"] == ["LT-023"]
    assert [c["held"] for c in e12.claims(analysis)] == [True, False, True]
    assert [c["held"] for c in _committed("claims.json")] == [True, False, True]


def test_charts_and_replays_render(tmp_path, monkeypatch):
    from lab.experiments import load_sibling

    charts = load_sibling(EPISODE / "charts.py")
    monkeypatch.setattr(charts, "OUT", tmp_path)
    analysis = _committed("analysis.json")
    assert all(p.exists() for p in [*charts.diagnosis(analysis), *charts.cost(analysis)])
    replays = load_sibling(EPISODE / "replays.py")
    text = replays.markdown("LT-023", "title", ("structured", "structured-stop"))
    assert "**Stopped:** stalled." in text
