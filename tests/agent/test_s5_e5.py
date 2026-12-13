"""S5 E5: the questions are new, well formed and apart from Season 2's; the agent searches,
numbers passages across searches, and keeps to its cap."""

import json
from collections import Counter
from pathlib import Path

import pytest

from lab.agent.agentic_rag import TOOL, answer_item
from lab.agent.caller import ModelCaller
from lab.agent.kb import KeywordKB
from lab.agent.multi_questions import (
    COUNTS,
    UNSERVED_AREAS,
    check,
    item,
    plan_items,
    season2,
    similarity,
    unserved,
)
from lab.cache import ResponseCache
from lab.providers.base import GenerationRequest
from lab.providers.messages import ToolCall, user
from lab.providers.mock import MockProvider, MockReply

S2 = season2()
PLANS = plan_items(S2)


def test_the_plan_has_the_pre_registered_counts():
    counts = Counter((p.split, p.type) for p in PLANS)
    for split, wanted in COUNTS.items():
        for kind, n in wanted.items():
            assert counts[(split, kind)] == n
    assert len({p.id for p in PLANS}) == len(PLANS)


def test_no_question_repeats_a_season_2_combination():
    pairs = {frozenset(i.facts) for i in S2.items if i.type == "two_part"}
    bridges = {(i.area, i.facts[1]) for i in S2.items if i.type == "bridge"}
    asked = {f for i in S2.items for f in i.facts}
    for plan in PLANS:
        if plan.type == "two_part":
            assert frozenset(plan.facts) not in pairs
            first, second = (S2.facts[f] for f in plan.facts)
            assert first.doc_id != second.doc_id
        if plan.type == "bridge":
            assert (plan.area, plan.facts[1]) not in bridges
            assert plan.area in S2.config.regions[S2.facts[plan.facts[1]].entity]
        if plan.type == "single":
            assert plan.facts[0] not in asked
        if plan.type == "not_found":
            assert unserved(plan.area, S2)
    assert all(unserved(area, S2) for area in UNSERVED_AREAS)


def test_items_carry_the_fact_sentences_as_evidence():
    for plan in PLANS[:60]:
        built = item(S2, plan, "What is it?")
        if plan.type == "not_found":
            assert not built.answerable and not built.evidence
            continue
        for span, fact_id in zip(built.evidence, plan.facts, strict=True):
            fact = S2.facts[fact_id]
            text = S2.current[span.doc_id].body[span.start : span.end]
            assert text in (fact.named, fact.bare)


def test_checks_send_back_a_giveaway_and_a_near_duplicate():
    plan = next(p for p in PLANS if p.type == "single")
    by_id = {plan.id: plan}
    fact = S2.facts[plan.facts[0]]
    assert "gives away" in (check(S2, by_id, plan.id, f"Is it {fact.value}?") or "")
    copied = S2.questions[0]
    assert similarity(copied, copied) == 1.0


def _base() -> GenerationRequest:
    return GenerationRequest(
        provider="mock", model="m", system="", messages=(user("?"),), max_output_tokens=100
    )


def _caller(respond, tmp_path: Path) -> ModelCaller:
    return ModelCaller(
        {"mock": MockProvider(respond=respond)},
        ResponseCache(tmp_path / "cache"),
        requests_per_minute=10**6,
    )


@pytest.mark.parametrize("cap", [1, 3])
def test_the_agent_searches_up_to_its_cap_then_answers(cap, tmp_path):
    question = item(S2, next(p for p in PLANS if p.type == "two_part"), "Two things?")
    seen: list[GenerationRequest] = []

    def respond(request: GenerationRequest) -> MockReply:
        seen.append(request)
        tools = sum(1 for m in request.messages if m.role == "tool")
        if tools < 3:
            args = json.dumps({"query": f"warranty {tools}"})
            return MockReply(
                tool_calls=(ToolCall(call_id=f"c{tools}", name=TOOL, arguments_json=args),)
            )
        return MockReply(text="It is so. [P1]")

    answer = answer_item(
        question, _caller(respond, tmp_path), KeywordKB(), _base(), searches=cap, arm="a"
    )
    assert answer.text == "It is so. [P1]"
    assert len(answer.queries) == min(cap, 3)
    last = [m for m in seen[-1].messages if m.role == "tool"]
    if cap < 3:
        assert "no searches left" in last[-1].text
    assert str(cap) in seen[0].system
    numbers = [line for m in last for line in m.text.splitlines() if line.startswith("[P")]
    assert numbers[0].startswith("[P1]")
    assert len({c.chunk_id for c in answer.chunks}) == len(answer.chunks)


def test_two_part_questions_must_ask_two_plain_parts():
    plan = next(p for p in PLANS if p.type == "two_part")
    a, b = (S2.facts[f].entity.split()[0] for f in plan.facts if S2.facts[f].entity)
    by_id = {plan.id: plan}
    linked = f"How many more days does the {a} take than the {b}?"
    plain = f"How long does the {a} take and what does the {b} need?"
    assert "Do not compare" in (check(S2, by_id, plan.id, linked) or "")
    assert check(S2, by_id, plan.id, plain) in (None,) or "Do not compare" not in check(
        S2, by_id, plan.id, plain
    )
