"""S5 E5's replays: chosen test questions, one search against the agent, from the committed run.
No model calls.

    uv run python episodes/s5-e5-agentic-rag/replays.py

Writes results/replays/replay-<question>.md: the question, the reference answer, and for each
arm its searches, the passages it was given, its answer and the judge's verdict.
"""

import json
from pathlib import Path
from typing import Any

HERE = Path(__file__).parent
TEST = HERE / "results" / "test"
OUT = HERE / "results" / "replays"
QUESTIONS = HERE.parents[1] / "datasets" / "halvard-multi" / "test.jsonl"
# A bridge the pipeline missed and the agent found with a second search; a not-found question
# where the agent filled the gap from its own knowledge.
CHOSEN = {
    "E5-BRIDGE-005": "The second search finds the region",
    "E5-NOTFOUND-005": "The agent fills a gap the library leaves",
}
ARMS = {"pipeline": "One search (S2 reference)", "agent": "Agent, up to 8 searches"}


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]


def pipeline_view(question_id: str) -> dict[str, Any]:
    rows = read_jsonl(TEST / "pipeline" / "log.jsonl")
    row = next(r for r in rows if r["item_id"] == question_id)
    return {
        "queries": row["queries"],
        "passages": row["prompt_chunks"],
        "answer": row["answer"]["text"],
        "verdict": row["verdict"],
    }


def agent_view(question_id: str) -> dict[str, Any]:
    answer = next(r for r in read_jsonl(TEST / "agent" / "answers.jsonl") if r["id"] == question_id)
    judged = next(r for r in read_jsonl(TEST / "agent" / "judged.jsonl") if r["id"] == question_id)
    return {
        "queries": answer["queries"],
        "passages": answer["chunk_ids"],
        "answer": answer["answer"],
        "verdict": judged["verdict"],
    }


def verdict_line(verdict: dict[str, Any] | None, answerable: bool) -> str:
    if verdict is None:
        return "No verdict."
    right = verdict["correct"] and verdict["faithful"] if answerable else verdict["declined"]
    return f"**{'Right' if right else 'Wrong'}.** The judge: {verdict['reason']}"


def markdown(question: dict[str, Any], title: str) -> str:
    lines = [
        f"# {question['id']}: {title}",
        "",
        f"**Question:** {question['question']}",
        "",
        f"**Reference answer:** {question['answer']}",
        "",
    ]
    for arm, view in (("pipeline", pipeline_view), ("agent", agent_view)):
        seen = view(question["id"])
        lines += [f"## {ARMS[arm]}", ""]
        for n, query in enumerate(seen["queries"], 1):
            lines.append(f"{n}. Search: \"{query}\"")
        lines += [
            "",
            f"**Passages given:** {', '.join(seen['passages'])}",
            "",
            f"**Answer:** {seen['answer']}",
            "",
            verdict_line(seen["verdict"], question.get("answerable", True)),
            "",
        ]
    return "\n".join(lines)


def main() -> None:
    questions = {q["id"]: q for q in read_jsonl(QUESTIONS)}
    OUT.mkdir(parents=True, exist_ok=True)
    for question_id, title in CHOSEN.items():
        path = OUT / f"replay-{question_id}.md"
        path.write_text(markdown(questions[question_id], title), encoding="utf-8", newline="\n")
        print(path)


if __name__ == "__main__":
    main()
