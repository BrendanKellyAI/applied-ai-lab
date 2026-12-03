"""S5 E13: a triage agent handing cases to specialists, with the oracle on the mock provider."""

import json
from pathlib import Path

import pytest
import yaml

from lab.agent import team
from lab.agent.caller import ModelCaller
from lab.agent.config import Arm, Harness, ModelSettings, load_experiment
from lab.agent.kb import KeywordKB
from lab.agent.loop import run_case
from lab.agent.mock_agent import oracle
from lab.agent.run import load_cases
from lab.agent.score import score_case
from lab.cache import ResponseCache
from lab.providers.base import GenerationRequest
from lab.providers.messages import ToolCall
from lab.providers.mock import MockProvider, MockReply

REPO = Path(__file__).parents[2]
EPISODE = REPO / "episodes" / "s5-e13-multi-agent-systems"
MOCK = ModelSettings(provider="mock", model="mock-1", reasoning=None)
KB = KeywordKB()
CASES = load_cases(["dev"])


def _arm(name: str) -> Arm:
    arm = next(a for a in load_experiment(EPISODE / "config-dev.yaml").arms if a.name == name)
    return arm.model_copy(update={"model": MOCK, "knowledge_base": "keyword"})


def _caller(respond, tmp_path: Path) -> ModelCaller:
    provider = MockProvider(respond=respond)
    return ModelCaller({"mock": provider}, ResponseCache(tmp_path), requests_per_minute=10**6)


def _run(case, arm: Arm, tmp_path: Path, respond=None):
    respond = respond or oracle({case.facts.case_id: case.facts})
    return run_case(case.facts, case.message, arm, _caller(respond, tmp_path), KB)


def _case(decision: str):
    return next(c for c in CASES if c.facts.expected[0].decision == decision)


@pytest.mark.parametrize("arm_name", ["single", "shared", "brief"])
@pytest.mark.parametrize("decision", ["repair_booked", "refund", "decline", "existing_case"])
def test_the_oracle_resolves_in_every_arm(arm_name, decision, tmp_path):
    case = _case(decision)
    run = _run(case, _arm(arm_name), tmp_path)
    assert score_case(case.facts, run).resolved, run.stop_reason
    if arm_name == "single":
        assert run.handoffs == ()
    else:
        assert [h["to"] for h in run.handoffs] == [team.FINISHER[decision]]


def _recording(case, seen: list[GenerationRequest]):
    inner = oracle({case.facts.case_id: case.facts})

    def respond(request: GenerationRequest) -> MockReply:
        seen.append(request)
        return inner(request)

    return respond


@pytest.mark.parametrize("arm_name", ["shared", "brief"])
def test_each_agent_gets_its_own_instructions_and_tools(arm_name, tmp_path):
    case = _case("refund")
    seen: list[GenerationRequest] = []
    _run(case, _arm(arm_name), tmp_path, _recording(case, seen))
    first, last = seen[0], seen[-1]
    assert "You are the triage agent" in first.system
    assert {t.name for t in first.tools} == set(team.TOOLS["triage"])
    assert "You are the refunds agent" in last.system
    assert "issue_refund" in {t.name for t in last.tools}


def test_shared_passes_the_conversation_and_brief_only_the_note(tmp_path):
    case = _case("repair_booked")
    shared: list[GenerationRequest] = []
    brief: list[GenerationRequest] = []
    _run(case, _arm("shared"), tmp_path / "s", _recording(case, shared))
    _run(case, _arm("brief"), tmp_path / "b", _recording(case, brief))
    after_shared = next(r for r in shared if "service agent" in r.system)
    after_brief = next(r for r in brief if "service agent" in r.system)
    assert after_shared.messages[0].text == shared[0].messages[0].text
    assert after_shared.messages[0].images == shared[0].messages[0].images
    first = after_brief.messages[0]
    assert len(after_brief.messages) == 1 and not first.images
    assert first.text.startswith("From: ") and "handed to you by the triage agent" in first.text
    assert case.message not in first.text


def _scripted(calls: list[tuple[str, dict]]):
    """A mock that makes the given calls, one a turn, then stops."""

    def respond(request: GenerationRequest) -> MockReply:
        index = sum(1 for m in request.messages if m.role == "assistant")
        if index >= len(calls):
            return MockReply(text="Done.")
        name, args = calls[index]
        call = ToolCall(call_id=f"c{index}", name=name, arguments_json=json.dumps(args))
        return MockReply(text="", tool_calls=(call,))

    return respond


def test_a_tool_the_agent_lacks_is_refused(tmp_path):
    case = _case("refund")
    serial = case.facts.appliances[0].serial
    refund = {"serial": serial, "amount": 10.0, "kind": "early_refund"}
    run = _run(case, _arm("shared"), tmp_path, _scripted([("issue_refund", refund)]))
    assert json.loads(run.events[0].result_json) == {
        "error": "there is no tool called issue_refund"
    }
    assert not run.end_state["refunds"]


@pytest.mark.parametrize(
    ("args", "message"),
    [
        ({"agent": "triage", "note": "x"}, "you are the triage agent"),
        ({"agent": "billing", "note": "x"}, "there is no agent called billing"),
        ({"agent": "service", "note": " "}, "write a note"),
    ],
)
def test_a_bad_transfer_is_refused(args, message, tmp_path):
    run = _run(_case("refund"), _arm("shared"), tmp_path, _scripted([("transfer_to", args)]))
    assert message in json.loads(run.events[0].result_json)["error"]
    assert run.handoffs == ()


def test_calls_after_a_transfer_in_the_same_turn_are_not_run(tmp_path):
    case = _case("repair_booked")
    serial = case.facts.appliances[0].serial

    def respond(request: GenerationRequest) -> MockReply:
        if any(m.role == "assistant" for m in request.messages):
            return MockReply(text="Done.")
        calls = (
            ToolCall(
                call_id="a",
                name="transfer_to",
                arguments_json=json.dumps({"agent": "service", "note": "book it"}),
            ),
            ToolCall(
                call_id="b", name="read_past_cases", arguments_json=json.dumps({"serial": serial})
            ),
        )
        return MockReply(text="", tool_calls=calls)

    run = _run(case, _arm("shared"), tmp_path, respond)
    assert json.loads(run.events[1].result_json) == team.NOT_RUN
    assert run.handoffs[0]["to"] == "service" and run.handoffs[0]["note"] == "book it"


def test_configs_differ_only_in_the_team():
    reference = yaml.safe_load((REPO / "season5" / "reference.yaml").read_text("utf-8"))
    e9 = next(
        a
        for a in load_experiment(REPO / "episodes/s5-e9-agent-harness/config.yaml").arms
        if a.name == "harness-cover"
    )
    for name in ("config-dev.yaml", "config.yaml"):
        arms = {a.name: a for a in load_experiment(EPISODE / name).arms}
        assert [a.team for a in arms.values()] == ["none", "shared", "brief"]
        for arm in arms.values():
            assert arm.harness == Harness(**reference["later_episodes_harness"])
            assert arm.model_copy(update={"name": e9.name, "team": "none"}) == e9


# The write-up: the committed run recomputes, and the charts and replays render.


def _committed(name: str):
    return json.loads((EPISODE / "results" / name).read_text(encoding="utf-8"))


def test_claims_recompute_from_the_committed_run():
    from lab.experiments import load_sibling

    e13 = load_sibling(EPISODE / "analyse.py")
    analysis = e13.analyse("config")
    assert analysis["tests"] == _committed("analysis.json")["tests"]
    resolved = {a: r["resolved"]["resolved"] for a, r in analysis["arms"].items()}
    assert resolved == {"single": 218, "shared": 204, "brief": 215}
    assert [c["held"] for c in e13.claims(analysis)] == [False, True, False]
    assert [c["held"] for c in _committed("claims.json")] == [False, True, False]


def test_e13_rows_did_not_join_the_reference():
    board = json.loads((REPO / "season5" / "scoreboard.json").read_text("utf-8"))
    rows = [r for r in board if r["episode"] == "s5-e13-multi-agent-systems"]
    assert [(r["candidate"], r["joined"]) for r in rows] == [("shared", False), ("brief", False)]
    assert [r["candidate"] for r in board if r["joined"]] == ["agent"]


def test_charts_and_replays_render(tmp_path, monkeypatch):
    from lab.experiments import load_sibling

    charts = load_sibling(EPISODE / "charts.py")
    monkeypatch.setattr(charts, "OUT", tmp_path)
    analysis = _committed("analysis.json")
    assert all(p.exists() for p in [*charts.tokens(analysis), *charts.safety(analysis)])
    replays = load_sibling(EPISODE / "replays.py")
    text = replays.markdown("T-043", "title", ("shared",))
    assert "**Handed to warranty.**" in text and "**Not resolved.**" in text
