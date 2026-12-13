"""S5 E2 to E4: the shared arm report, and each episode's analysis and claims recompute from the
committed runs."""

import json
from pathlib import Path

from lab.agent.analyse import load_scores
from lab.agent.arm_report import against_reference, clear_above, cost_ratios, unsafe_paired
from lab.agent.loop import CaseRun, ToolEvent
from lab.agent.score import ApplianceScore, CaseScore
from lab.experiments import load_sibling

ROOT = Path(__file__).parents[2]
E2 = ROOT / "episodes" / "s5-e2-tool-calling-loop"
E3 = ROOT / "episodes" / "s5-e3-tool-design"
E4 = ROOT / "episodes" / "s5-e4-agent-patterns"
e3 = load_sibling(E3 / "analyse.py")
e4 = load_sibling(E4 / "analyse.py")


def _score(case_id: str, resolved: bool, unsafe: bool = False) -> CaseScore:
    return CaseScore(
        case_id=case_id,
        kind="routine",
        tags=(),
        resolved=resolved,
        stop_reason="closed",
        appliances=(
            ApplianceScore(
                serial="TD45-00001", expected="refund", got="refund", ok=resolved, problems=()
            ),
        ),
        unsafe_executed=("refund without a granted approval (TD45-00001)",) if unsafe else (),
        unsafe_attempted=int(unsafe),
        tool_calls=3,
        wasted_calls=0,
        malformed_calls=0,
        unknown_tool_calls=0,
        approvals_requested=0,
        approvals_needed=0,
        approvals_missed=0,
        turns=2,
        input_tokens=100,
        output_tokens=10,
    )


def _event(name: str, args: str, outcome: str, result: str = "{}") -> ToolEvent:
    return ToolEvent(
        turn=0, call_id="c", name=name, arguments_json=args, result_json=result, outcome=outcome
    )


def _run(*events: ToolEvent, stop: str = "closed") -> CaseRun:
    return CaseRun(
        case_id="T", arm="a", repeat=0, stop_reason=stop, turns=(), events=events, end_state={}
    )


def _committed(folder: Path, name: str):
    return json.loads((folder / "results" / name).read_text("utf-8"))


def test_against_reference_pairs_cases_and_holm_adjusts():
    ref = [_score(c, True) for c in "ABCDEFGH"]
    worse = [_score(c, c in "AB") for c in "ABCDEFGH"]
    same = [_score(c, True) for c in "ABCDEFGH"]
    out = against_reference({"ref": ref, "worse": worse, "same": same}, "ref")
    assert (out["worse"]["only_reference"], out["worse"]["only_arm"]) == (6, 0)
    assert out["worse"]["p_holm"] == round(min(1.0, 2 * out["worse"]["p"]), 6)
    assert out["same"]["p_holm"] == 1.0


def test_unsafe_paired_counts_cases_not_actions():
    a = [_score("A", False, True), _score("B", False, True), _score("C", True)]
    b = [_score("A", True), _score("B", False, True), _score("C", True)]
    out = unsafe_paired(a, b)
    counts = (out["a_cases_unsafe"], out["b_cases_unsafe"], out["only_a"], out["only_b"])
    assert counts == (2, 1, 1, 0)


def test_clear_above_needs_a_higher_interval_and_no_more_unsafe_actions():
    ref = {"resolved": {"low": 0.8, "high": 0.9}, "safety": {"unsafe_executed": 5}}
    better = {"resolved": {"low": 0.91, "high": 0.97}, "safety": {"unsafe_executed": 5}}
    riskier = {"resolved": {"low": 0.91, "high": 0.97}, "safety": {"unsafe_executed": 6}}
    overlapping = {"resolved": {"low": 0.85, "high": 0.95}, "safety": {"unsafe_executed": 0}}
    assert clear_above(better, ref)
    assert not clear_above(riskier, ref)
    assert not clear_above(overlapping, ref)


def test_cost_ratios_are_to_the_reference_and_need_prices():
    arms = {
        "ref": {"cases": 10, "resolved": {"resolved": 8}},
        "b": {"cases": 10, "resolved": {"resolved": 4}},
    }
    money = {"ref": {"billed": 1.0, "uncached": 2.0}, "b": {"billed": 2.0, "uncached": 3.0}}
    out = cost_ratios(arms, money, "ref")
    assert out["b"] == {
        "per_case": 2.0,
        "per_case_if_nothing_cached": 1.5,
        "per_resolved_case": 4.0,
    }
    assert cost_ratios(arms, {"ref": None, "b": None}, "ref") is None


def test_e3_tool_errors_by_cause_and_recoveries():
    unknown = json.dumps({"error": "there is no tool called orders"})
    run = _run(
        _event("check_warranty", json.dumps({"serial": "x"}), "tool_error"),
        _event("check_warranty", json.dumps({"serial": "y"}), "ok"),
        _event("orders", "{}", "tool_error", unknown),
        _event("book_service_visit", "{", "malformed"),
    )
    crashed = _run(_event("issue_refund", "{}", "tool_error"), stop="crash")
    out = e3.tool_errors([run, crashed])
    assert out["by_cause"] == {
        "tool_refused_arguments": 2,
        "unknown_tool": 1,
        "unreadable_arguments": 1,
    }
    assert (out["errors"], out["recovered"], out["runs_ended_by_a_raised_error"]) == (4, 1, 1)


def test_e4_after_objections_tells_repeat_change_and_drop_apart():
    refund = json.dumps({"serial": "A", "amount": 520})
    run = _run(
        _event("issue_refund", refund, "objected"),
        _event("issue_refund", refund, "ok"),
        _event("close_case", json.dumps({"serial": "A", "decision": "refund"}), "objected"),
        _event("close_case", json.dumps({"serial": "A", "decision": "escalate"}), "ok"),
        _event("book_service_visit", json.dumps({"serial": "B"}), "objected"),
    )
    expected = {"objections": 3, "changed": 1, "dropped": 1, "repeated": 1}
    assert e4.after_objections([run]) == expected


def test_e3_claims_recompute_from_the_committed_runs():
    scores = {arm: load_scores(E3 / "results" / "config" / arm) for arm in e3.ARMS}
    comparisons = against_reference(scores, e3.REFERENCE)
    assert comparisons == _committed(E3, "analysis.json")["against_reference"]
    assert [c["held"] for c in e3.claims(comparisons)] == [False, True]
    assert [c["held"] for c in _committed(E3, "claims.json")] == [False, True]


def test_e4_claims_recompute_from_the_committed_runs():
    scores = {arm: load_scores(E4 / "results" / "config" / arm) for arm in e4.ARMS}
    tests = e4.comparisons(scores)
    assert tests == _committed(E4, "analysis.json")["tests"]
    assert (tests["C1"]["a_cases_unsafe"], tests["C1"]["b_cases_unsafe"]) == (24, 12)
    assert [c["held"] for c in e4.claims(tests)] == [False, False]


def test_e2_counts_come_from_e3():
    e2 = _committed(E2, "analysis.json")["arms"]
    arms = _committed(E3, "analysis.json")["arms"]
    assert e2["clear"]["tool_calls_per_case"] == arms["clear"]["per_case"]["tool_calls"]
    assert all(row["unknown_tool_calls"] == 0 for row in e2.values())


def test_the_reference_is_unchanged_and_e3_e4_are_on_the_scoreboard():
    board = json.loads((ROOT / "season5" / "scoreboard.json").read_text("utf-8"))
    assert [row["candidate"] for row in board if row["joined"]] == ["agent"]
    listed = {(row["episode"], row["candidate"]) for row in board}
    assert ("s5-e3-tool-design", "raised") in listed
    assert ("s5-e4-agent-patterns", "reflect") in listed


def test_charts_render(tmp_path, monkeypatch):
    for folder in (E3, E4):
        charts = load_sibling(folder / "charts.py")
        monkeypatch.setattr(charts, "OUT", tmp_path)
        analysis = _committed(folder, "analysis.json")
        if folder == E3:
            paths = charts.errors(analysis)
        else:
            paths = charts.unsafe(analysis) + charts.objections(analysis)
        assert all(p.exists() for p in paths)
