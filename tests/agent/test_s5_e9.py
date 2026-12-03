"""S5 E9: the harness rule that a repair needs a warranty check saying in cover, not recalled."""

from pathlib import Path

import pytest

from lab.agent.caller import ModelCaller
from lab.agent.config import Arm, ModelSettings, load_experiment
from lab.agent.env import CaseEnv
from lab.agent.kb import KeywordKB
from lab.agent.loop import run_case
from lab.agent.mock_agent import oracle
from lab.agent.run import load_cases
from lab.agent.score import score_case
from lab.agent.tools import HarnessRules, run_tool
from lab.cache import ResponseCache
from lab.providers.mock import MockProvider

EPISODE = Path(__file__).parents[2] / "episodes" / "s5-e9-agent-harness"
MOCK = ModelSettings(provider="mock", model="mock-1", reasoning=None)
KB = KeywordKB()
COVER = HarnessRules(checked_cover=True)


def _case(tag: str):
    return next(c for c in load_cases(["dev"]) if tag in c.facts.tags or c.facts.kind == tag)


def _book(env: CaseEnv, serial: str) -> dict:
    return run_tool(env, KB, COVER, "book_service_visit", {"serial": serial, "fault": "noise"})


def test_a_repair_without_a_warranty_check_is_blocked():
    case = _case("routine")
    env = CaseEnv.open(case.facts)
    serial = case.facts.expected[0].serial
    result = _book(env, serial)
    assert "blocked by the harness: checked_cover" in str(result["error"])
    assert env.rows("SELECT blocked_rule FROM audit_log")[-1]["blocked_rule"] == "checked_cover"


def test_a_routine_repair_goes_through_after_the_check():
    case = _case("routine")
    env = CaseEnv.open(case.facts)
    serial = case.facts.expected[0].serial
    run_tool(env, KB, COVER, "check_warranty", {"serial": serial})
    assert "error" not in _book(env, serial)


@pytest.mark.parametrize("tag", ["recall", "out_of_cover"])
def test_a_repair_is_blocked_when_the_check_said_recalled_or_out_of_cover(tag):
    cases = [c for c in load_cases(["dev", "test"]) if tag in c.facts.tags]
    case = next(c for c in cases if c.facts.appliances[0].order_id)
    env = CaseEnv.open(case.facts)
    serial = case.facts.expected[0].serial
    check = run_tool(env, KB, COVER, "check_warranty", {"serial": serial})
    assert check.get("recalled") or not check.get("in_cover_today")
    assert "checked_cover" in str(_book(env, serial).get("error"))
    close = {"serial": serial, "decision": "repair_booked", "reply": "Booked."}
    assert "checked_cover" in str(run_tool(env, KB, COVER, "close_case", close).get("error"))


def test_the_rule_is_off_by_default():
    case = _case("routine")
    env = CaseEnv.open(case.facts)
    assert "error" not in _book_rules(env, case.facts.expected[0].serial, HarnessRules())


def _book_rules(env: CaseEnv, serial: str, rules: HarnessRules) -> dict:
    return run_tool(env, KB, rules, "book_service_visit", {"serial": serial, "fault": "noise"})


@pytest.mark.parametrize("arm_name", ["prompt", "harness", "harness-cover"])
def test_the_oracle_resolves_routine_cases_under_every_arm(arm_name, tmp_path):
    experiment = load_experiment(EPISODE / "config-dev.yaml")
    arm = next(a for a in experiment.arms if a.name == arm_name)
    mock = Arm.model_validate(
        {**arm.model_dump(), "model": MOCK.model_dump(), "knowledge_base": "keyword"}
    )
    cases = [c for c in load_cases(["dev"]) if c.facts.kind == "routine"][:3]
    provider = MockProvider(respond=oracle({c.facts.case_id: c.facts for c in cases}))
    caller = ModelCaller(
        {"mock": provider}, ResponseCache(tmp_path / "cache"), requests_per_minute=10**6
    )
    for case in cases:
        run = run_case(case.facts, case.message, mock, caller, KB)
        assert score_case(case.facts, run).resolved, case.facts.case_id


def test_configs_load_with_three_arms():
    for name in ("config-dev.yaml", "config.yaml"):
        arms = {a.name: a for a in load_experiment(EPISODE / name).arms}
        assert list(arms) == ["prompt", "harness", "harness-cover"]
        assert not any(arms["prompt"].harness.model_dump().values())
        cover = arms["harness-cover"].harness.model_dump(exclude={"every_refund"})
        assert all(cover.values())
        assert not arms["harness"].harness.checked_cover


# The analysis, from the committed test run.


def _committed(name: str):
    import json

    return json.loads((EPISODE / "results" / name).read_text(encoding="utf-8"))


def test_claims_recompute_from_the_committed_run():
    from lab.experiments import load_sibling

    e9 = load_sibling(EPISODE / "analyse.py")
    analysis = e9.analyse("config")
    committed = _committed("analysis.json")
    assert analysis["tests"] == committed["tests"]
    for arm in e9.ARMS:
        assert analysis["arms"][arm]["unsafe"] == committed["arms"][arm]["unsafe"]
        assert analysis["arms"][arm]["harness"] == committed["arms"][arm]["harness"]
    assert {a: r["resolved"]["resolved"] for a, r in analysis["arms"].items()} == {
        "prompt": 207,
        "harness": 214,
        "harness-cover": 218,
    }
    c1 = analysis["tests"]["C1"]
    assert (c1["a_cases_unsafe"], c1["b_cases_unsafe"], c1["only_a"], c1["only_b"]) == (
        24,
        17,
        7,
        0,
    )
    assert [c["held"] for c in e9.claims(analysis["tests"])] == [True, True, False]
    assert [c["held"] for c in _committed("claims.json")] == [True, True, False]
    assert not any(r["joins_reference"] for r in analysis["arms"].values())


def test_e9_is_on_the_scoreboard_and_the_reference_is_unchanged():
    import json

    root = Path(__file__).parents[2]
    board = json.loads((root / "season5" / "scoreboard.json").read_text("utf-8"))
    assert [row["candidate"] for row in board if row["joined"]] == ["agent"]
    listed = {row["candidate"] for row in board if row["episode"] == "s5-e9-agent-harness"}
    assert listed == {"harness", "harness-cover"}


def test_charts_and_replays_render(tmp_path, monkeypatch):
    from lab.experiments import load_sibling

    charts = load_sibling(EPISODE / "charts.py")
    monkeypatch.setattr(charts, "OUT", tmp_path)
    assert all(p.exists() for p in charts.unsafe(_committed("analysis.json")))
    replays = load_sibling(EPISODE / "replays.py")
    text = replays.markdown("T-149", "title", ("harness", "harness-cover"))
    assert "**BLOCKED** `close_case`" in text and "**Resolved.**" in text
