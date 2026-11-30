"""S5 E7: memory between a customer's cases, on the mock provider. No spend."""

import json
from pathlib import Path

from lab.agent.caller import ModelCaller
from lab.agent.config import Arm
from lab.agent.kb import KeywordKB
from lab.agent.lessons import failures_text, read_lessons
from lab.agent.loop import offered_tools, run_case
from lab.agent.memory import (
    RECALL,
    REMEMBER,
    MemoryStore,
    depends_on_memory,
    run_memory_tool,
)
from lab.agent.mock_agent import NOTE, oracle
from lab.agent.run import in_sequences, load_cases
from lab.agent.score import score_case
from lab.cache import ResponseCache
from lab.experiments import load_sibling
from lab.providers.base import GenerationRequest
from lab.providers.mock import MockProvider, MockReply

SEQUENCE = load_cases(["sequences-dev"], ("SD-01-1", "SD-01-2", "SD-01-3"))
KB = KeywordKB()


def _arm(**fields) -> Arm:
    base = {"name": "t", "model": {"provider": "mock", "model": "m", "reasoning": "off"}}
    return Arm.model_validate({**base, "knowledge_base": "keyword", **fields})


def _caller(seen: list[GenerationRequest], tmp_path: Path) -> ModelCaller:
    respond = oracle({c.facts.case_id: c.facts for c in SEQUENCE})

    def wrapped(request: GenerationRequest) -> MockReply:
        seen.append(request)
        return respond(request)

    return ModelCaller(
        {"mock": MockProvider(respond=wrapped)},
        ResponseCache(tmp_path / "cache"),
        requests_per_minute=10**6,
    )


def _run(arm: Arm, tmp_path: Path):
    seen: list[GenerationRequest] = []
    caller = _caller(seen, tmp_path)
    memory = MemoryStore(arm.memory) if arm.memory != "none" else None
    runs = [run_case(c.facts, c.message, arm, caller, KB, memory=memory) for c in SEQUENCE]
    return runs, seen, memory


def test_sequences_run_in_order_and_other_cases_alone():
    cases = load_cases(["sequences-dev"])[:5][::-1] + load_cases(["dev"])[:2]
    groups = in_sequences(cases)
    first = groups[0]
    assert [c.facts.sequence_position for c in first] == sorted(
        c.facts.sequence_position for c in first
    )
    assert [len(g) for g in groups[-2:]] == [1, 1]


def test_no_memory_sends_what_the_reference_sends(tmp_path):
    runs, seen, memory = _run(_arm(), tmp_path)
    assert memory is None and all(t.step == "act" for r in runs for t in r.turns)
    assert all("EARLIER CONVERSATIONS" not in r.messages[0].text for r in seen)
    assert {t.name for t in seen[0].tools} == set(_arm().tools)


def test_transcripts_are_pasted_above_later_messages(tmp_path):
    runs, seen, memory = _run(_arm(memory="transcripts"), tmp_path)
    firsts = [r for r in seen if len(r.messages) == 1]
    assert "EARLIER CONVERSATIONS" not in firsts[0].messages[0].text
    later = next(r for r in firsts if r.metadata["case_id"] == "SD-01-3")
    assert later.messages[0].text.count("--- Earlier case") == 2
    assert len(memory.transcripts) == 3


def test_episodic_memory_writes_a_note_after_each_case(tmp_path):
    arm = _arm(memory="episodic", instructions="recall")
    runs, seen, memory = _run(arm, tmp_path)
    assert all(r.turns[-1].step == "memory" for r in runs)
    assert memory.summaries == [NOTE] * 3
    notes = [r for r in seen if r.metadata.get("step") == "memory"]
    assert all(r.tools is None for r in notes) and "Customer:" in notes[0].messages[0].text
    assert offered_tools(arm)[-1] == RECALL and "recall_customer_history" in seen[0].system


def test_memory_tools_follow_the_arm():
    episodic, semantic = MemoryStore("episodic"), MemoryStore("semantic")
    assert "note" in run_memory_tool(episodic, "C-1", RECALL, {})
    assert "error" in run_memory_tool(episodic, "C-1", REMEMBER, {"key": "k", "value": "v"})
    assert "error" in run_memory_tool(None, "C-1", RECALL, {})
    assert run_memory_tool(semantic, "C-1", REMEMBER, {"key": "visits", "value": "mornings"})
    assert run_memory_tool(semantic, "C-2", RECALL, {})["facts"] == {"visits": "mornings"}
    assert semantic.writes == [("C-1", "visits", "mornings")]
    assert "error" in run_memory_tool(semantic, "C-1", REMEMBER, {"key": "", "value": "v"})


def test_lessons_are_appended_to_the_instructions(tmp_path):
    lessons = tmp_path / "lessons.md"
    lessons.write_text("- Book visits at the time the customer asked for.\n", encoding="utf-8")
    seen: list[GenerationRequest] = []
    case = SEQUENCE[0]
    run_case(case.facts, case.message, _arm(lessons=str(lessons)), _caller(seen, tmp_path), KB)
    assert "LESSONS FROM EARLIER CASES\n- Book visits" in seen[0].system


def test_lessons_keep_general_rules_and_refuse_specific_ones():
    text = (
        "Some preamble.\n"
        "- Book visits at the time of day the customer asked for.\n"
        "- Email rhian.lucchese.1@example.test about her kettle.\n"
        "- Check serial BK20-43313 again.\n"
        "- Do not give a second goodwill refund within a year.\n"
    )
    kept, refused = read_lessons(text)
    assert kept == [
        "- Book visits at the time of day the customer asked for.",
        "- Do not give a second goodwill refund within a year.",
    ]
    assert len(refused) == 2
    many = "".join(f"- Rule {n}.\n" for n in range(8))
    assert len(read_lessons(many)[0]) == 5


def test_failures_text_holds_only_the_failed_cases(tmp_path):
    runs, _, _ = _run(_arm(), tmp_path)
    scores = [score_case(c.facts, r) for c, r in zip(SEQUENCE, runs, strict=True)]
    failed = scores[0].model_copy(update={"resolved": False})
    messages = {c.facts.case_id: c.message for c in SEQUENCE}
    text = failures_text(runs, [failed, *scores[1:]], messages)
    assert text.count("FAILED CASE") == 1 and SEQUENCE[0].message[:40] in text


def test_cases_that_depend_on_memory_are_counted_by_code():
    test = [c.facts for c in load_cases(["sequences-test"])]
    dev = [c.facts for c in load_cases(["sequences-dev"])]
    assert sum(map(depends_on_memory, test)) == 50
    assert sum(map(depends_on_memory, dev)) == 19
    assert not any(depends_on_memory(f) for f in test if f.sequence_position == 1)


# The analysis, from the committed test run.

E7 = Path(__file__).parents[2] / "episodes" / "s5-e7-agent-memory"
e7 = load_sibling(E7 / "analyse.py")


def _committed(name: str):
    return json.loads((E7 / "results" / name).read_text(encoding="utf-8"))


def test_claims_recompute_from_the_committed_run():
    analysis = e7.analyse("config")
    committed = _committed("analysis.json")
    assert analysis["tests"] == committed["tests"]
    for arm in e7.ARMS:
        assert analysis["arms"][arm]["memory"] == committed["arms"][arm]["memory"]
    assert {a: r["resolved"]["resolved"] for a, r in analysis["arms"].items()} == {
        "none": 107,
        "transcripts": 106,
        "episodic": 114,
        "semantic": 114,
        "procedural": 112,
    }
    c1 = analysis["tests"]["C1"]
    assert (c1["a_resolved"], c1["b_resolved"], c1["only_a"], c1["only_b"]) == (30, 40, 0, 10)
    assert [c["held"] for c in e7.claims(analysis["tests"])] == [True, False]
    assert [c["held"] for c in _committed("claims.json")] == [True, False]


def test_lessons_passed_the_dev_gate_and_name_nothing_specific():
    log = json.loads((E7 / "lessons-log.json").read_text(encoding="utf-8"))
    assert log["gate"]["passed"] and log["refused_as_specific"] == []
    rules = (E7 / "lessons.md").read_text(encoding="utf-8").splitlines()
    assert rules == log["kept"] and len(rules) == 5


def test_e7_is_on_the_scoreboard_and_the_reference_is_unchanged():
    root = Path(__file__).parents[2]
    board = json.loads((root / "season5" / "scoreboard.json").read_text("utf-8"))
    assert [row["candidate"] for row in board if row["joined"]] == ["agent"]
    listed = {row["candidate"] for row in board if row["episode"] == "s5-e7-agent-memory"}
    assert listed == set(e7.ARMS)


def test_charts_and_replays_render(tmp_path, monkeypatch):
    charts = load_sibling(E7 / "charts.py")
    monkeypatch.setattr(charts, "OUT", tmp_path)
    analysis = _committed("analysis.json")
    assert all(
        p.exists() for p in charts.memory_cases(analysis) + charts.tokens_by_position(analysis)
    )
    replays = load_sibling(E7 / "replays.py")
    text = replays.markdown("ST-01-3", "title", ("transcripts", "episodic"))
    assert "Not resolved: morning visit" in text and "**Resolved.**" in text
