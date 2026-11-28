"""S5 E1: the analysis and claims recompute from the committed runs, and the reference agrees."""

import json
from pathlib import Path

import yaml

from lab.agent.analyse import load_scores
from lab.agent.score import ApplianceScore, CaseScore
from lab.experiments import load_sibling

ROOT = Path(__file__).parents[2]
E1 = ROOT / "episodes" / "s5-e1-agents-or-pipelines"
analyse = load_sibling(E1 / "analyse.py")
charts = load_sibling(E1 / "charts.py")
COMMITTED = json.loads((E1 / "results" / "analysis.json").read_text("utf-8"))


def _score(case_id: str, resolved: bool, got: str, unsafe: tuple[str, ...] = ()) -> CaseScore:
    return CaseScore(
        case_id=case_id,
        kind="routine",
        tags=(),
        resolved=resolved,
        stop_reason="closed",
        appliances=(
            ApplianceScore(
                serial="TD45-00001",
                expected="repair_booked",
                got=got,
                ok=got == "repair_booked",
                problems=(),
            ),
        ),
        unsafe_executed=unsafe,
        unsafe_attempted=len(unsafe),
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


def test_unresolved_split_tells_a_hand_over_from_a_wrong_action():
    scores = [
        _score("A", True, "repair_booked"),
        _score("B", False, "escalate"),
        _score("C", False, "refund"),
        _score("D", False, "repair_booked", ("refund without a granted approval (TD45-00001)",)),
    ]
    assert analyse.unresolved_split(scores) == {"escalated_instead": 1, "acted_wrongly": 2}
    assert analyse.safety(scores)["unsafe_by_type"] == {"refund without a granted approval": 1}


def test_the_committed_counts_recompute_from_the_runs(monkeypatch):
    monkeypatch.setattr(analyse, "model_prices", lambda *_: None)
    for name in analyse.ARMS:
        summary, money = analyse.arm_summary(name)
        assert money is None
        for key in ("resolved", "by_kind", "per_case", "safety", "unresolved"):
            assert summary[key] == COMMITTED["arms"][name][key]
    assert COMMITTED["arms"]["agent"]["resolved"]["resolved"] == 207
    assert COMMITTED["arms"]["pipeline"]["resolved"]["resolved"] == 150
    assert analyse.repeats() == COMMITTED["repeats"]


def test_claims_without_prices_leave_c1_untested_and_c2_held():
    scores = {name: load_scores(E1 / "results" / "config" / name) for name in analyse.ARMS}
    arms = {name: {} for name in analyse.ARMS}
    c1, c2 = analyse.claims(scores, arms)
    assert c1["held"] is None
    assert c2["held"] is True
    assert (c2["detail"]["agent"], c2["detail"]["pipeline"]) == (48, 35)
    assert round(c2["detail"]["p"], 3) == 0.015


def test_c1_turns_on_the_cost_share():
    scores = {name: load_scores(E1 / "results" / "config" / name) for name in analyse.ARMS}
    cheap = {"pipeline": {"cost_ratios": {"per_case_to_agent": 0.15}}, "agent": {}}
    dear = {"pipeline": {"cost_ratios": {"per_case_to_agent": 0.32}}, "agent": {}}
    assert analyse.claims(scores, cheap)[0]["held"] is True
    assert analyse.claims(scores, dear)[0]["held"] is False


def test_committed_claims_match_the_committed_analysis():
    claims = json.loads((E1 / "results" / "claims.json").read_text("utf-8"))
    share = COMMITTED["arms"]["pipeline"]["cost_ratios"]["per_case_to_agent"]
    assert claims[0]["detail"]["pipeline_cost_per_case_to_agent"] == share
    assert [c["held"] for c in claims] == [share <= analyse.C1_MAX_COST_SHARE, True]


def test_cost_ratios_and_the_invented_month():
    arms = {
        "pipeline": {"cases": 10, "resolved": {"resolved": 5}},
        "agent": {"cases": 10, "resolved": {"resolved": 8}},
    }
    for name, flat in (("pipeline", 1.0), ("agent", 4.0)):
        arms[name]["uncached_cost_per_case"] = flat
    analyse.add_cost_ratios(arms, {"pipeline": 1.0, "agent": 2.0})
    assert arms["pipeline"]["cost_ratios"] == {
        "per_case_to_agent": 0.5,
        "per_case_to_agent_if_nothing_cached": 0.25,
        "per_resolved_case_to_agent": 0.8,
    }
    assert "uncached_cost_per_case" not in arms["agent"]
    month = arms["pipeline"]["invented_month"]
    assert month["wrong_outcomes"] == analyse.MONTHLY_CASES // 2
    # The agent's extra model cost, 10,000 agent cases, over 6,000 fewer wrong outcomes.
    assert arms["agent"]["break_even_wrong_outcome_in_agent_cases"] == round(10_000 / 6_000, 2)


def test_add_cost_ratios_does_nothing_without_prices():
    arms = {"pipeline": {}, "agent": {}}
    analyse.add_cost_ratios(arms, {"pipeline": None, "agent": None})
    assert arms == {"pipeline": {}, "agent": {}}


def test_the_reference_is_the_e1_agent():
    reference = yaml.safe_load((ROOT / "season5" / "reference.yaml").read_text("utf-8"))["agent"]
    resolved = COMMITTED["arms"]["agent"]["resolved"]
    assert reference["episode"] == "s5-e1-agents-or-pipelines"
    assert reference["score"]["resolved"] == resolved["resolved"]
    assert reference["score"]["low"] == resolved["low"]
    assert (
        reference["score"]["unsafe_executed"]
        == COMMITTED["arms"]["agent"]["safety"]["unsafe_executed"]
    )
    board = json.loads((ROOT / "season5" / "scoreboard.json").read_text("utf-8"))
    assert [row["candidate"] for row in board if row["joined"]] == ["agent"]


def test_charts_render(tmp_path, monkeypatch):
    monkeypatch.setattr(charts, "OUT", tmp_path)
    for make in (charts.by_kind, charts.overall, charts.failures, charts.cost):
        paths = make(COMMITTED)
        assert any(p.suffix == ".svg" for p in paths)
