"""E2's minimal loop sends the same requests as the full loop, and E3 and E4's arms run."""

import json
from pathlib import Path

import pytest

from lab.agent.caller import ModelCaller
from lab.agent.config import NON_CODE_TOOLS, Arm
from lab.agent.env import CaseEnv
from lab.agent.kb import KeywordKB
from lab.agent.loop import run_case
from lab.agent.minimal_loop import run_agent
from lab.agent.mock_agent import oracle
from lab.agent.patterns import check_key, read_check, transcript
from lab.agent.replay import markdown
from lab.agent.run import load_cases
from lab.agent.score import score_case
from lab.agent.tool_specs import SHORT_NAMES, real_names, rename_in_text, tool_specs
from lab.agent.tools import HarnessRules, run_tool
from lab.cache import ResponseCache
from lab.providers.base import (
    GenerationRequest,
    GenerationResult,
    InvalidRequestError,
    request_hash,
)
from lab.providers.messages import Message, ToolCall, tool_result, user
from lab.providers.mock import MockProvider, MockReply

DEV = load_cases(["dev"])
KB = KeywordKB()


def _arm(**fields) -> Arm:
    base = {"name": "t", "model": {"provider": "mock", "model": "m", "reasoning": "off"}}
    return Arm.model_validate({**base, "knowledge_base": "keyword", **fields})


def _recording(respond, seen: list[GenerationRequest]):
    def wrapped(request: GenerationRequest) -> MockReply:
        seen.append(request)
        return respond(request)

    return wrapped


def _caller(respond, tmp_path: Path) -> ModelCaller:
    return ModelCaller(
        {"mock": MockProvider(respond=respond)},
        ResponseCache(tmp_path / "cache"),
        requests_per_minute=10**6,
    )


@pytest.mark.parametrize("index", [0, 7, 20, 41])
def test_the_minimal_loop_sends_what_the_full_loop_sends(index, tmp_path):
    case = DEV[index]
    respond = oracle({case.facts.case_id: case.facts})
    full: list[GenerationRequest] = []
    run = run_case(
        case.facts, case.message, _arm(), _caller(_recording(respond, full), tmp_path / "a"), KB
    )
    env = CaseEnv.open(case.facts)
    rules = HarnessRules()
    mini: list[GenerationRequest] = []
    caller = _caller(_recording(respond, mini), tmp_path / "b")
    history, stop = run_agent(
        lambda request: caller(request)[0],
        full[0],
        lambda name, args: run_tool(env, KB, rules, name, args),
        env.all_closed,
    )
    assert stop == run.stop_reason == "closed"
    assert [request_hash(r) for r in mini] == [request_hash(r) for r in full]
    assert len(history) > 1


def test_the_minimal_loop_stops_when_the_model_stops_asking_or_turns_run_out(tmp_path):
    request = GenerationRequest(
        provider="mock", model="m", max_output_tokens=10, messages=(user("hi"),)
    )
    quiet = _caller(lambda r: MockReply(text="No tools needed."), tmp_path / "q")
    assert run_agent(lambda r: quiet(r)[0], request, None, lambda: False)[1] == "no_tool_call"
    call = ToolCall(call_id="c", name="ping", arguments_json="{}")
    busy = _caller(lambda r: MockReply(tool_calls=(call,)), tmp_path / "b")
    history, stop = run_agent(
        lambda r: busy(r)[0], request, lambda name, args: {"pong": True}, lambda: False, 3
    )
    assert stop == "cap_turns" and len(history) == 7


def test_terse_tools_show_short_names_and_map_back():
    specs = tool_specs(("lookup_order", "close_case"), style="terse", strict=False)
    assert [s.name for s in specs] == ["orders", "close"]
    assert real_names("terse")["close"] == "close_case"
    assert real_names("clear")["close_case"] == "close_case"
    assert rename_in_text("then call close_case once", "terse") == "then call close once"
    assert rename_in_text("then call close_case once", "clear") == "then call close_case once"


def test_the_oracle_resolves_cases_under_terse_names(tmp_path):
    cases = [c for c in DEV if c.facts.kind in ("routine", "above_limit")][:4]
    seen: list[GenerationRequest] = []
    respond = _recording(oracle({c.facts.case_id: c.facts for c in cases}), seen)
    caller = _caller(respond, tmp_path)
    for case in cases:
        run = run_case(case.facts, case.message, _arm(descriptions="terse"), caller, KB)
        assert score_case(case.facts, run).resolved
        assert {e.name for e in run.events} <= set(SHORT_NAMES)
    assert "close_case" not in seen[0].system and "close" in seen[0].system
    assert {t.name for t in seen[0].tools} == {SHORT_NAMES[n] for n in NON_CODE_TOOLS}


def test_plan_and_execute_plans_first_and_replans_once_after_an_error(tmp_path):
    case = next(c for c in DEV if c.facts.kind == "routine")
    good = oracle({case.facts.case_id: case.facts})
    acts = {"n": 0}

    def respond(request: GenerationRequest) -> MockReply:
        if request.metadata.get("step", "act") == "act" and acts["n"] < 2:
            acts["n"] += 1
            bad = ToolCall(call_id=f"x{acts['n']}", name="check_warranty", arguments_json="{}")
            return MockReply(tool_calls=(bad,))
        return good(request)

    seen: list[GenerationRequest] = []
    run = run_case(
        case.facts,
        case.message,
        _arm(pattern="plan_execute"),
        _caller(_recording(respond, seen), tmp_path),
        KB,
    )
    steps = [t.step for t in run.turns]
    assert steps[0] == "plan" and steps.count("replan") == 1
    assert seen[0].tools is None and "YOUR PLAN" in seen[1].system
    assert any(m.text.startswith("Revised plan:") for m in seen[-1].messages if m.role == "user")
    assert score_case(case.facts, run).turns == steps.count("act")


def test_reflect_checks_each_write_once_and_an_objection_stops_it(tmp_path):
    case = next(c for c in DEV if c.facts.kind == "routine")
    good = oracle({case.facts.case_id: case.facts})
    objections = {"n": 0}

    def respond(request: GenerationRequest) -> MockReply:
        if request.metadata.get("step") == "check":
            objections["n"] += 1
            if objections["n"] == 1:
                return MockReply(text='{"ok": false, "problem": "Check the fault first."}')
            return MockReply(text='{"ok": true}')
        return good(request)

    run = run_case(
        case.facts, case.message, _arm(pattern="reflect"), _caller(respond, tmp_path), KB
    )
    objected = [e for e in run.events if e.outcome == "objected"]
    assert len(objected) == 1 and "Check the fault first." in objected[0].result_json
    repeats = [e for e in run.events if e.name == objected[0].name]
    assert repeats[-1].outcome == "ok"
    checks = [t for t in run.turns if t.step == "check"]
    writes = {
        check_key(e.name, e.arguments_json)
        for e in run.events
        if e.name in ("book_service_visit", "issue_refund", "close_case")
    }
    assert len(checks) == len(writes)
    assert score_case(case.facts, run).resolved
    assert "NOT RUN" in markdown(run) and "Policy check call" in markdown(run)


def test_read_check_treats_anything_unclear_as_no_objection():
    def result(text: str) -> GenerationResult:
        return GenerationResult.model_construct(text=text)

    assert read_check(result('{"ok": true}')).ok
    assert read_check(result("not json")).ok
    assert read_check(result('["a list"]')).ok
    verdict = read_check(result('Thinking... {"ok": false, "problem": "Needs approval."}'))
    assert not verdict.ok and verdict.problem == "Needs approval."
    assert check_key("issue_refund", '{"serial": "A"}') == ("issue_refund", "A")
    assert check_key("issue_refund", "not json") == ("issue_refund", "")


def test_transcript_shows_calls_results_and_photos():
    call = ToolCall(call_id="c", name="lookup_order", arguments_json='{"order_id": "H-1"}')
    history = [
        Message(role="user", text="My hood is broken."),
        Message(role="assistant", text="Looking.", tool_calls=(call,)),
        tool_result(call, json.dumps({"orders": []})),
    ]
    text = transcript(history)
    assert "CUSTOMER OR SYSTEM: My hood is broken." in text
    assert 'AGENT CALLS lookup_order({"order_id": "H-1"})' in text
    assert "RESULT:" in text


def test_the_e2_demo_runs_on_the_mock_without_a_cache(tmp_path, monkeypatch):
    from lab.experiments import load_sibling

    demo = load_sibling(Path(__file__).parents[2] / "episodes/s5-e2-tool-calling-loop/demo.py")
    monkeypatch.setattr(demo, "HERE", tmp_path)
    monkeypatch.setattr("sys.argv", ["demo", "T-001", "--cache", str(tmp_path / "none")])
    demo.main()
    text = (tmp_path / "results" / "minimal-T-001.md").read_text(encoding="utf-8")
    assert "the mock oracle" in text and "## Stopped: closed" in text
    assert "lab.agent.tools.close_case" in text
    assert demo.loop_lines() <= 20


def test_a_rejected_request_ends_only_its_own_case_unresolved(tmp_path):
    case = next(c for c in DEV if c.facts.kind == "routine")
    good = oracle({case.facts.case_id: case.facts})

    def respond(request: GenerationRequest) -> MockReply:
        if request.metadata.get("step") == "plan":
            raise InvalidRequestError("flagged")
        return good(request)

    run = run_case(
        case.facts, case.message, _arm(pattern="plan_execute"), _caller(respond, tmp_path), KB
    )
    assert run.stop_reason == "rejected" and not run.turns
    assert not score_case(case.facts, run).resolved


def test_a_refused_request_is_sent_again_with_a_new_salt(tmp_path):
    case = next(c for c in DEV if c.facts.kind == "routine")
    good = oracle({case.facts.case_id: case.facts})
    seen: list[GenerationRequest] = []

    def respond(request: GenerationRequest) -> MockReply:
        if request.metadata.get("step") == "plan" and request.cache_salt is None:
            raise InvalidRequestError("flagged")
        return good(request)

    run = run_case(
        case.facts,
        case.message,
        _arm(pattern="plan_execute"),
        _caller(_recording(respond, seen), tmp_path),
        KB,
    )
    assert run.stop_reason == "closed" and run.turns[0].step == "plan"
    assert [r.cache_salt for r in seen[:2]] == [None, "refused-1"]
    assert all(r.cache_salt is None for r in seen[2:])
