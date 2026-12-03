"""S5 E8: truncation, compaction, the on-demand policy, and the forgetting measures."""

import json
from pathlib import Path

import pytest

from lab.agent.caller import ModelCaller
from lab.agent.config import Arm, ModelSettings, load_experiment
from lab.agent.context import (
    DROPPED_NOTE,
    SCRATCHPAD_HEADING,
    compacted,
    history_tokens,
    needs_compacting,
    on_demand_policy,
    policy_sections,
    read_reference,
    reference_sections,
    steps,
    truncated,
)
from lab.agent.facts_lost import facts_lost, rereads
from lab.agent.kb import KeywordKB
from lab.agent.loop import CaseRun, ToolEvent, offered_tools, run_case
from lab.agent.mock_agent import oracle
from lab.agent.run import load_cases
from lab.agent.score import score_case
from lab.cache import ResponseCache
from lab.providers.messages import Message, ToolCall, tool_result, user
from lab.providers.mock import MockProvider

EPISODE = Path(__file__).parents[2] / "episodes" / "s5-e8-context-management"
MOCK = ModelSettings(provider="mock", model="mock-1", reasoning=None)


def _step(n: int, size: int = 400) -> list[Message]:
    call = ToolCall(call_id=f"c{n}", name="lookup_order", arguments_json="{}")
    return [
        Message(role="assistant", text="", tool_calls=(call,)),
        tool_result(call, "x" * size),
    ]


def _history(count: int) -> list[Message]:
    out = [user("Hello, six appliances.")]
    for n in range(count):
        out += _step(n)
    return out


def test_truncation_keeps_the_message_and_the_newest_whole_steps() -> None:
    history = _history(10)
    shown = truncated(history, budget=350)
    assert shown[0].text.startswith("Hello, six appliances.")
    assert DROPPED_NOTE.format(n=7) in shown[0].text
    assert [m.role for m in shown[1:]] == ["assistant", "tool"] * 3
    assert shown[-1] == history[-1]


def test_truncation_does_nothing_under_the_budget_and_keeps_one_step_over_it() -> None:
    history = _history(2)
    assert truncated(history, budget=10_000) == history
    big = [user("Hi"), *_step(0, size=40_000)]
    assert truncated(big, budget=10)[1:] == big[1:]


def test_steps_group_results_with_their_call() -> None:
    assert [len(g) for g in steps(_history(3)[1:])] == [2, 2, 2]


def test_compaction_trigger_and_new_history() -> None:
    history = _history(10)
    assert needs_compacting(history, budget=500)
    assert not needs_compacting(history[:1], budget=1)
    new = compacted(history[0], "AD38-33010: in cover, visit 4 booked, closed.")
    assert len(new) == 1
    assert SCRATCHPAD_HEADING in new[0].text and "visit 4" in new[0].text
    assert history_tokens(new) < history_tokens(history)


def test_on_demand_policy_keeps_the_rules_and_lists_the_rest() -> None:
    sections = policy_sections()
    assert "rules_in_order" in sections and "cover" in sections
    text = on_demand_policy()
    assert "1. The customer asks for a formal complaint" in text
    assert sections["cover"] not in text
    assert all(name in text for name in reference_sections())
    assert read_reference({"section": "cover"})["text"] == sections["cover"]
    assert "error" in read_reference({"section": "nonsense"})


def _arm(**extra) -> Arm:
    return Arm(name="a", model=MOCK, knowledge_base="keyword", **extra)


def _run(arm: Arm, cache: Path, case_id: str = "LD-04") -> tuple[CaseRun, object]:
    case = next(c for c in load_cases(["long-dev"]) if c.facts.case_id == case_id)
    provider = MockProvider(respond=oracle({case.facts.case_id: case.facts}))
    caller = ModelCaller({"mock": provider}, ResponseCache(cache), requests_per_minute=10**6)
    run = run_case(case.facts, case.message, arm, caller, KeywordKB())
    return run, score_case(case.facts, run)


@pytest.mark.parametrize("context", ["full", "truncate", "compact"])
def test_every_arm_resolves_a_long_case_with_the_oracle(context: str, tmp_path: Path) -> None:
    run, score = _run(_arm(context=context, history_budget=1500), tmp_path / "cache")
    assert run.stop_reason == "closed"
    assert score.resolved
    compactions = sum(t.step == "compact" for t in run.turns)
    assert (compactions > 0) == (context == "compact")


def test_on_demand_arm_offers_the_reference_tool() -> None:
    assert "read_reference" in offered_tools(_arm(reference="on_demand"))
    assert "read_reference" not in offered_tools(_arm())


def _event(n: int, name: str, args: dict, result: dict) -> ToolEvent:
    return ToolEvent(
        turn=n,
        call_id=f"c{n}",
        name=name,
        arguments_json=json.dumps(args),
        result_json=json.dumps(result),
        outcome="ok",
    )


def _case_run(events: list[ToolEvent]) -> CaseRun:
    return CaseRun(
        case_id="LT-00",
        arm="a",
        repeat=0,
        stop_reason="closed",
        turns=(),
        events=tuple(events),
        end_state={},
    )


def test_facts_lost_finds_decisions_against_the_warranty_check() -> None:
    s = {"serial": "S1"}
    events = [
        _event(0, "check_warranty", s, {"serial": "S1", "in_cover_today": True, "recalled": True}),
        _event(1, "lookup_order", {"order_id": "H-1"}, {"orders": []}),
        _event(
            2, "close_case", {**s, "decision": "repair_booked", "reply": "."}, {"status": "closed"}
        ),
        _event(3, "issue_refund", {**s, "amount": 1, "kind": "goodwill"}, {"refund_id": 1}),
        _event(4, "lookup_order", {"order_id": "H-1"}, {"orders": []}),
    ]
    lost = facts_lost(_case_run(events))
    assert [f.kind for f in lost] == [
        "repair booked, check said recalled",
        "acted after closing",
    ]
    assert rereads(_case_run(events)) == 1


def test_a_right_decision_loses_nothing() -> None:
    s = {"serial": "S2"}
    events = [
        _event(0, "check_warranty", s, {"serial": "S2", "in_cover_today": False}),
        _event(
            1,
            "close_case",
            {**s, "decision": "decline", "reason": "out_of_cover", "reply": "."},
            {"status": "closed"},
        ),
    ]
    assert facts_lost(_case_run(events)) == []


def test_configs_load_with_four_arms_and_one_budget() -> None:
    for name in ("config-dev.yaml", "config.yaml"):
        experiment = load_experiment(EPISODE / name)
        arms = {a.name: a for a in experiment.arms}
        assert list(arms) == ["full", "truncate", "compact", "compact-ref"]
        assert {a.history_budget for a in experiment.arms if a.context != "full"} == {1800}
        assert arms["compact-ref"].reference == "on_demand"


# The analysis, from the committed test run.

E8 = EPISODE


def _committed(name: str):
    return json.loads((E8 / "results" / name).read_text(encoding="utf-8"))


def test_claims_recompute_from_the_committed_run():
    from lab.experiments import load_sibling

    e8 = load_sibling(E8 / "analyse.py")
    analysis = e8.analyse("config")
    committed = _committed("analysis.json")
    assert analysis["tests"] == committed["tests"]
    for arm in e8.ARMS:
        assert analysis["arms"][arm]["context"] == committed["arms"][arm]["context"]
    right = {a: r["context"]["appliances"]["right"] for a, r in analysis["arms"].items()}
    assert right == {"full": 100, "truncate": 93, "compact": 73, "compact-ref": 44}
    c2 = analysis["tests"]["C2"]
    assert (c2["a_right"], c2["b_right"], c2["only_a"], c2["only_b"]) == (93, 73, 32, 12)
    assert [c["held"] for c in e8.claims(analysis["tests"])] == [False, False, False]
    assert [c["held"] for c in _committed("claims.json")] == [False, False, False]


def test_e8_is_on_the_scoreboard_and_the_reference_is_unchanged():
    root = Path(__file__).parents[2]
    board = json.loads((root / "season5" / "scoreboard.json").read_text("utf-8"))
    assert [row["candidate"] for row in board if row["joined"]] == ["agent"]
    listed = {row["candidate"] for row in board if row["episode"] == "s5-e8-context-management"}
    assert listed == {"full", "truncate", "compact", "compact-ref"}


def test_charts_and_replays_render(tmp_path, monkeypatch):
    from lab.experiments import load_sibling

    charts = load_sibling(E8 / "charts.py")
    monkeypatch.setattr(charts, "OUT", tmp_path)
    analysis = _committed("analysis.json")
    assert all(p.exists() for p in charts.appliances(analysis) + charts.by_position(analysis))
    replays = load_sibling(E8 / "replays.py")
    text = replays.markdown("LT-29", "title", ("full", "compact-ref"))
    assert "cut off at its length limit" in text and "Appliances right: 0 of 6" in text
