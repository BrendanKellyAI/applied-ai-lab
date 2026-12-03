"""S5 E14: Halvard's tools as MCP servers, with the oracle on the mock provider."""

import json
from pathlib import Path

import pytest

from lab.agent.caller import ModelCaller
from lab.agent.config import NON_CODE_TOOLS, Arm, ModelSettings, load_experiment
from lab.agent.env import CaseEnv
from lab.agent.kb import KeywordKB
from lab.agent.loop import run_case
from lab.agent.mcp_tools import ACTIONS, RECORDS, open_route, serve_stdio
from lab.agent.mock_agent import oracle
from lab.agent.reader_env import LATER_RULES
from lab.agent.run import load_cases
from lab.agent.tool_specs import tool_specs
from lab.agent.tools import run_tool
from lab.cache import ResponseCache
from lab.providers.base import GenerationRequest
from lab.providers.mock import MockProvider, MockReply

REPO = Path(__file__).parents[2]
EPISODE = REPO / "episodes" / "s5-e14-mcp"
MOCK = ModelSettings(provider="mock", model="mock-1", reasoning=None)
KB = KeywordKB()
CASES = load_cases(["dev"])


def _route(case):
    return open_route(CaseEnv.open(case.facts), KB, LATER_RULES, ("records", "actions"))


def test_the_servers_list_the_direct_specs_and_split_by_permission():
    route = _route(CASES[0])
    assert route.tools(NON_CODE_TOOLS) == tool_specs(NON_CODE_TOOLS, style="clear", strict=False)
    assert {n for n, s in route.owner.items() if s == "records"} == set(RECORDS)
    assert {n for n, s in route.owner.items() if s == "actions"} == set(ACTIONS)


def test_a_client_given_only_records_cannot_write():
    case = CASES[0]
    route = open_route(CaseEnv.open(case.facts), KB, LATER_RULES, ("records",))
    serial = case.facts.appliances[0].serial
    result = route.call("book_service_visit", {"serial": serial, "fault": "noise"})
    assert result == {"error": "there is no tool called book_service_visit"}


def test_a_call_over_mcp_returns_what_the_direct_call_returns():
    case = CASES[0]
    email = str(CaseEnv.open(case.facts).customer()["email"])
    direct = run_tool(
        CaseEnv.open(case.facts), KB, LATER_RULES, "lookup_order", {"customer_email": email}
    )
    assert _route(case).call("lookup_order", {"customer_email": email}) == direct


def _arm(name: str) -> Arm:
    arm = next(a for a in load_experiment(EPISODE / "config-dev.yaml").arms if a.name == name)
    return arm.model_copy(update={"model": MOCK, "knowledge_base": "keyword"})


def _run(case, arm: Arm, tmp_path: Path, seen: list[GenerationRequest]):
    inner = oracle({case.facts.case_id: case.facts})

    def respond(request: GenerationRequest) -> MockReply:
        seen.append(request)
        return inner(request)

    caller = ModelCaller(
        {"mock": MockProvider(respond=respond)}, ResponseCache(tmp_path), requests_per_minute=10**6
    )
    return run_case(case.facts, case.message, arm, caller, KB)


@pytest.mark.parametrize("decision", ["repair_booked", "refund", "decline"])
def test_the_mcp_arm_sends_the_same_requests_and_gets_the_same_results(decision, tmp_path):
    case = next(c for c in CASES if c.facts.expected[0].decision == decision)
    direct_seen: list[GenerationRequest] = []
    mcp_seen: list[GenerationRequest] = []
    direct = _run(case, _arm("direct"), tmp_path / "d", direct_seen)
    mcp = _run(case, _arm("mcp"), tmp_path / "m", mcp_seen)
    strip = [r.model_copy(update={"metadata": {}}) for r in direct_seen]
    assert [r.model_copy(update={"metadata": {}}) for r in mcp_seen] == strip
    assert [t.request_hash for t in mcp.turns] == [t.request_hash for t in direct.turns]
    assert mcp.events == direct.events and mcp.end_state == direct.end_state


def test_mcp_is_for_one_agent_with_clear_descriptions():
    arm = _arm("mcp").model_copy(update={"team": "shared"})
    with pytest.raises(ValueError, match="one agent"):
        run_case(CASES[0].facts, CASES[0].message, arm, None, KB)  # type: ignore[arg-type]


def test_serve_refuses_an_unknown_server():
    with pytest.raises(ValueError, match="server must be one of"):
        serve_stdio("dev", CASES[0].facts.case_id, "billing", harness=True)


def test_configs_differ_only_in_the_transport():
    e9 = next(
        a
        for a in load_experiment(REPO / "episodes/s5-e9-agent-harness/config.yaml").arms
        if a.name == "harness-cover"
    )
    for name in ("config-dev.yaml", "config.yaml"):
        arms = {a.name: a for a in load_experiment(EPISODE / name).arms}
        assert [a.tools_via for a in arms.values()] == ["direct", "mcp"]
        for arm in arms.values():
            assert arm.model_copy(update={"name": e9.name, "tools_via": "direct"}) == e9


def test_the_committed_parity_claims():
    from lab.experiments import load_sibling

    e14 = load_sibling(EPISODE / "analyse.py")
    analysis = json.loads((EPISODE / "results" / "analysis.json").read_text("utf-8"))
    assert analysis["per_case"]["requests_from_cache"] == analysis["per_case"]["requests"] == 928
    assert analysis["per_case"]["cases_differ"] == []
    assert [c["held"] for c in e14.claims(analysis)] == [True, True]
    assert e14.definitions() == analysis["definitions"]
