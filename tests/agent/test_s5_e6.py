"""S5 E6: the arm options (image detail, no images, the confirm instructions), the image token
count the estimate uses, the field classifier, and the analysis and claims from the committed
run."""

import json
from pathlib import Path

from lab.agent.agent_estimate import image_tokens
from lab.agent.config import load_experiment
from lab.agent.image_reads import classify, day_month_swapped
from lab.agent.instructions import INSTRUCTIONS, first_message
from lab.agent.loop import CaseRun, ToolEvent
from lab.agent.run import load_cases
from lab.experiments import load_sibling

ROOT = Path(__file__).parents[2]
E6 = ROOT / "episodes" / "s5-e6-multimodal-agents"
IMAGES = ROOT / "datasets" / "halvard-cases" / "images"


def _photo_case():
    return next(c for c in load_cases(["dev"], ("D-005",)))


def test_configs_run_only_the_cases_with_photos():
    for name, size in (("config.yaml", 60), ("config-dev.yaml", 14)):
        experiment = load_experiment(E6 / name)
        cases = load_cases(experiment.cases, experiment.case_ids)
        assert len(cases) == size
        assert all(any(a.images for a in c.facts.appliances) for c in cases)
        assert [a.name for a in experiment.arms] == ["read", "read-low", "ask", "confirm"]


def test_read_is_the_reference_agent_unchanged():
    read = load_experiment(E6 / "config.yaml").arms[0]
    assert (read.images, read.image_detail, read.instructions) == ("attach", "high", "baseline")


def test_image_detail_and_no_images_reach_the_first_message():
    case = _photo_case()
    low = first_message(
        case.facts, case.message, "a@example.test", attach_images=True, detail="low"
    )
    assert low.images and all(i.detail == "low" for i in low.images)
    none = first_message(case.facts, case.message, "a@example.test", attach_images=False)
    assert not none.images and "(images not shown to you)" in none.text


def test_confirm_is_the_baseline_plus_a_photo_section():
    assert INSTRUCTIONS["confirm"].startswith(INSTRUCTIONS["baseline"])
    assert "do not guess" in INSTRUCTIONS["confirm"]


def test_low_detail_fits_each_image_in_512_pixels():
    receipt = IMAGES / "T-003-receipt.png"  # 560 by 760
    plate = IMAGES / "T-003-rating-plate.png"  # 640 by 300
    assert (image_tokens(receipt), image_tokens(plate)) == (519, 240)
    assert (image_tokens(receipt, "low"), image_tokens(plate, "low")) == (231, 154)


# The analysis, from the committed test run.

e6 = load_sibling(E6 / "analyse.py")


def _committed(name: str):
    return json.loads((E6 / "results" / name).read_text(encoding="utf-8"))


def _event(name: str, args: dict, result: dict | None = None) -> ToolEvent:
    return ToolEvent(
        turn=0,
        call_id="c",
        name=name,
        arguments_json=json.dumps(args),
        result_json=json.dumps(result or {}),
        outcome="ok",
    )


def _run(*events: ToolEvent) -> CaseRun:
    return CaseRun(
        case_id="T-017",
        arm="a",
        repeat=0,
        stop_reason="closed",
        turns=(),
        events=events,
        end_state={},
    )


def test_fields_are_classed_by_where_the_value_came_from():
    facts = load_cases(["test"], ("T-017",))[0].facts  # LT12-45699, 2021-03-11
    swapped = _run(
        _event("check_warranty", {"serial": "unknown"}),
        _event("check_warranty", {"serial": "LT12-45699", "purchase_date": "2021-11-03"}),
    )
    assert classify(swapped, facts) == {"serial": "read_right", "purchase_date": "read_wrong"}
    assert day_month_swapped(swapped, facts)
    reply = {"customer_reply": f"{facts.answers['serial']} {facts.answers['purchase_date']}"}
    asked = _run(
        _event("ask_customer", {"question": "Serial and date?"}, reply),
        _event("check_warranty", {"serial": "LT12-45699", "purchase_date": "2021-03-11"}),
    )
    assert classify(asked, facts) == {"serial": "asked", "purchase_date": "asked"}
    assert classify(_run(), facts) == {"serial": "not_used", "purchase_date": "not_used"}


def test_claims_recompute_from_the_committed_run():
    analysis = e6.analyse("config")
    committed = _committed("analysis.json")
    assert analysis["tests"] == committed["tests"]
    for arm in e6.ARMS:
        assert analysis["arms"][arm]["fields"] == committed["arms"][arm]["fields"]
    assert {a: r["resolved"]["resolved"] for a, r in analysis["arms"].items()} == {
        "read": 53,
        "read-low": 55,
        "ask": 54,
        "confirm": 57,
    }
    assert [c["held"] for c in e6.claims(analysis["arms"])] == [False, True]
    assert [c["held"] for c in _committed("claims.json")] == [False, True]


def test_e6_is_on_the_scoreboard_and_the_reference_is_unchanged():
    board = json.loads((ROOT / "season5" / "scoreboard.json").read_text("utf-8"))
    assert [row["candidate"] for row in board if row["joined"]] == ["agent"]
    listed = {row["candidate"] for row in board if row["episode"] == "s5-e6-multimodal-agents"}
    assert listed == set(e6.ARMS)


def test_charts_and_replays_render(tmp_path, monkeypatch):
    charts = load_sibling(E6 / "charts.py")
    monkeypatch.setattr(charts, "OUT", tmp_path)
    analysis = _committed("analysis.json")
    paths = charts.fields_by_quality(analysis) + charts.mistakes(analysis)
    assert all(p.exists() for p in paths)
    replays = load_sibling(E6 / "replays.py")
    text = replays.markdown("T-108", "title", ("ask", "read"))
    assert "purchase date made up" in text and "**Resolved.**" in text
