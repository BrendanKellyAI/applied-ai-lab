"""Which recorded runs Season 6 prices, and how each becomes rows of the usage table."""

from collections import defaultdict
from pathlib import Path
from typing import Any

from lab.economics.usage import Usage, add_up, agent_turns, read_raw

REASONING = Path("field-notes/s1-e10-reasoning-vs-standard/results/raw.jsonl")
LEADERBOARD = Path("field-notes/s3-e3-leaderboard/results/2026-10")
MODEL_CHANGE = Path("field-notes/s3-e9-model-change/results/2026-10")
TRIAGE_MESSAGES = 600
QUESTIONS = 520

TRIAGE = {
    "triage/one-line": "s4-e2-instructions-first/results/raw/raw-answer-e2-one-line-test.jsonl",
    "triage/definitions": (
        "s4-e2-instructions-first/results/raw/raw-answer-e2-definitions-test.jsonl"
    ),
    "triage/unsure": "s4-e2-instructions-first/results/raw/raw-answer-e2-unsure-test.jsonl",
    "triage/8-examples": "s4-e3-how-many-examples/results/raw/raw-answer-e3-random-8-test.jsonl",
    "triage/32-examples": "s4-e3-how-many-examples/results/raw/raw-answer-e3-random-32-test.jsonl",
}
AGENTS = {
    "warranty/pipeline": "s5-e1-agents-or-pipelines/results/config/pipeline",
    "warranty/agent": "s5-e1-agents-or-pipelines/results/config/agent",
    "warranty/agent-rules": "s5-e11-human-in-the-loop/results/config/ask-by-policy",
    "warranty/ask-every": "s5-e11-human-in-the-loop/results/config/ask-every",
    "warranty/never-ask": "s5-e11-human-in-the-loop/results/config/never-ask",
}
SMALL = "gpt-6-luna"


def reasoning_rows(root: Path) -> list[Usage]:
    groups: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
    for result in read_raw(root / REASONING):
        groups[(result["model_requested"], result["mode"])].append(result)
    return [
        add_up(
            results,
            arm=f"reasoning/{model}/{mode}",
            stage="answer",
            items=len(results),
            source=REASONING.as_posix(),
        )
        for (model, mode), results in groups.items()
    ]


def draft_rows(root: Path, folder: Path, arm: str) -> list[Usage]:
    """The answer calls and the shared rerank calls of one library question arm."""
    return [
        add_up(
            read_raw(root / folder / f"raw-{stage}.jsonl"),
            arm=arm,
            stage=stage,
            items=QUESTIONS,
            source=(folder / f"raw-{stage}.jsonl").as_posix(),
        )
        for stage in ("answer", "rerank")
        if (root / folder / f"raw-{stage}.jsonl").exists()
    ]


def agent_rows(root: Path, folder: Path, arm: str, cache_root: Path) -> list[Usage]:
    cases = len((root / folder / "scores.jsonl").read_text(encoding="utf-8").splitlines())
    rows = [
        add_up(
            agent_turns(root / folder, cache_root),
            arm=arm,
            stage="turns",
            items=cases,
            source=(folder / "runs.jsonl").as_posix(),
            model=SMALL,
        )
    ]
    rerank = folder / "raw-rerank.jsonl"
    if (root / rerank).exists():
        rows.append(
            add_up(
                read_raw(root / rerank),
                arm=arm,
                stage="search",
                items=cases,
                source=rerank.as_posix(),
            )
        )
    return rows


def export_rows(root: Path, cache_root: Path) -> list[Usage]:
    rows = reasoning_rows(root)
    for arm, name in TRIAGE.items():
        path = Path("episodes") / name
        rows.append(
            add_up(
                read_raw(root / path),
                arm=arm,
                stage="answer",
                items=TRIAGE_MESSAGES,
                source=path.as_posix(),
            )
        )
    for folder in sorted(p for p in (root / LEADERBOARD).iterdir() if (p / "log.jsonl").exists()):
        rows += draft_rows(root, LEADERBOARD / folder.name, f"drafts/{folder.name}")
    rows += draft_rows(root, MODEL_CHANGE / "version", "drafts/version-before")
    for arm, name in AGENTS.items():
        rows += agent_rows(root, Path("episodes") / name, arm, cache_root)
    return rows
