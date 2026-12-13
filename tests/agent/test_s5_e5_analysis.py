"""S5 E5's analysis: right, the pre-registered tests and the claims recompute from the committed
test run; charts and replays render."""

import json
from pathlib import Path

from lab.experiments import load_sibling

ROOT = Path(__file__).parents[2]
E5 = ROOT / "episodes" / "s5-e5-agentic-rag"
e5 = load_sibling(E5 / "analyse.py")


def _committed(name: str):
    return json.loads((E5 / "results" / name).read_text(encoding="utf-8"))


def _arm(right: dict[str, bool], passages: dict[str, tuple[str, ...]] | None = None):
    zero = e5.Tokens()
    return e5.Arm(
        right=right,
        searches=dict.fromkeys(right, 1),
        answer=dict.fromkeys(right, zero),
        rerank=dict.fromkeys(right, zero),
        judge=zero,
        answers=dict.fromkeys(right, ""),
        passages=passages or dict.fromkeys(right, ()),
    )


def test_right_means_correct_and_faithful_or_declined():
    items = e5.load_items()
    answerable = items["E5-BRIDGE-000"]
    not_found = items["E5-NOTFOUND-000"]
    verdict = {"correct": True, "faithful": False, "declined": False}
    assert not e5.is_right(answerable, verdict)
    assert e5.is_right(answerable, {**verdict, "faithful": True})
    assert not e5.is_right(not_found, {**verdict, "faithful": True})
    assert e5.is_right(not_found, {**verdict, "declined": True})
    assert not e5.is_right(answerable, None)


def test_mcnemar_counts_questions_only_one_arm_got_right():
    a = _arm({"q1": True, "q2": True, "q3": False, "q4": True})
    b = _arm({"q1": True, "q2": False, "q3": False, "q4": False})
    result = e5.mcnemar(a, b, ["q1", "q2", "q3", "q4"])
    assert (result["a_right"], result["b_right"], result["only_a"], result["only_b"]) == (
        3,
        1,
        2,
        0,
    )
    assert result["p"] == 0.5


def test_bridges_without_the_postcode_passage_are_counted():
    items = {k: v for k, v in e5.load_items().items() if k in ("E5-BRIDGE-000", "E5-BRIDGE-001")}
    arm = _arm(
        {"E5-BRIDGE-000": True, "E5-BRIDGE-001": True},
        {"E5-BRIDGE-000": ("POL-RET@2#30",), "E5-BRIDGE-001": ("POL-SER@2#29",)},
    )
    assert e5.bridges_without_postcode_passage(arm, items) == {"not_given": 1, "right_anyway": 1}


def test_claims_recompute_from_the_committed_run():
    items = e5.load_items()
    arms = e5.load_arms(items)
    tests = e5.tests(arms, items)
    assert tests == _committed("analysis.json")["tests"]
    c1 = tests["C1"]
    assert (c1["questions"], c1["a_right"], c1["b_right"]) == (79, 78, 54)
    assert {name: sum(arm.right.values()) for name, arm in arms.items()} == {
        "pipeline": 95,
        "agent": 118,
        "agent-capped": 113,
    }
    assert [c["held"] for c in _committed("claims.json")] == [True, False]


def test_c2_needs_both_halves():
    analysis = _committed("analysis.json")
    cheap = {
        "pipeline": {"per_single_question": 1.0},
        "agent": {"per_single_question": 2.5},
    }
    dear = {"pipeline": {"per_single_question": 1.0}, "agent": {"per_single_question": 1.1}}
    assert [c["held"] for c in e5.claims(analysis, cheap)] == [True, True]
    assert [c["held"] for c in e5.claims(analysis, dear)] == [True, False]
    assert [c["held"] for c in e5.claims(analysis, None)] == [True, False]


def test_e5_is_on_the_scoreboard_and_the_reference_is_unchanged():
    board = json.loads((ROOT / "season5" / "scoreboard.json").read_text("utf-8"))
    assert [row["candidate"] for row in board if row["joined"]] == ["agent"]
    listed = {(row["episode"], row["candidate"]) for row in board}
    assert ("s5-e5-agentic-rag", "agent-capped") in listed


def test_charts_and_replays_render(tmp_path, monkeypatch):
    charts = load_sibling(E5 / "charts.py")
    monkeypatch.setattr(charts, "OUT", tmp_path)
    analysis = _committed("analysis.json")
    paths = charts.by_type(analysis) + charts.searches(analysis)
    assert all(p.exists() for p in paths)
    replays = load_sibling(E5 / "replays.py")
    items = {q["id"]: q for q in replays.read_jsonl(replays.QUESTIONS)}
    text = replays.markdown(items["E5-BRIDGE-005"], "title")
    assert "**Wrong.**" in text and "**Right.**" in text
