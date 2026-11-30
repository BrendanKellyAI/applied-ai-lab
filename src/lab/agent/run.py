"""Running an agent experiment: every arm over every case, then scores and a summary per arm.

Results go to `<config folder>/results/<arm>/`: `runs.jsonl` (one trajectory per case and
repeat), `scores.jsonl` and `summary.json`. Model calls are cached, so a rerun is free.
"""

import json
from collections.abc import Sequence
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path

from lab.agent.caller import ModelCaller
from lab.agent.case_model import CaseFacts
from lab.agent.config import AgentExperiment, Arm
from lab.agent.kb import CORPUS, KeywordKB, KnowledgeBase, ReferenceKB
from lab.agent.loop import CaseRun, run_case
from lab.agent.memory import MemoryStore
from lab.agent.pipeline import run_pipeline
from lab.agent.score import CaseScore, score_case, summarise

CASES_DIR = CORPUS.parent / "halvard-cases" / "cases"


@dataclass(frozen=True)
class LoadedCase:
    facts: CaseFacts
    message: str


def load_cases(
    names: Sequence[str], case_ids: Sequence[str] = (), cases_dir: Path = CASES_DIR
) -> list[LoadedCase]:
    loaded = []
    for name in names:
        for line in (cases_dir / f"{name}.jsonl").read_text(encoding="utf-8").splitlines():
            row = json.loads(line)
            message = row.pop("message")
            for extra in ("attempt", "label_round"):
                row.pop(extra, None)
            loaded.append(LoadedCase(CaseFacts.model_validate(row), message))
    if case_ids:
        wanted = set(case_ids)
        loaded = [c for c in loaded if c.facts.case_id in wanted]
    return loaded


def knowledge_base(arm: Arm, caller: ModelCaller, cache_root: Path, folder: Path) -> KnowledgeBase:
    if arm.knowledge_base == "keyword":
        return KeywordKB()
    from lab.config import ProviderLimits
    from lab.runner import Runner

    runner = Runner(
        providers=caller.providers,
        cache=caller.cache,
        limits={name: ProviderLimits(max_concurrency=1) for name in caller.providers},
    )
    return ReferenceKB(runner=runner, cache_root=cache_root, folder=folder)


def run_arm(
    experiment: AgentExperiment,
    arm: Arm,
    cases: Sequence[LoadedCase],
    caller: ModelCaller,
    kb: KnowledgeBase,
    results: Path,
) -> dict[str, object]:
    folder = results / arm.name
    folder.mkdir(parents=True, exist_ok=True)
    jobs = [
        (group, repeat) for repeat in range(experiment.repeats) for group in in_sequences(cases)
    ]

    def one(job: tuple[list[LoadedCase], int]) -> list[tuple[CaseRun, CaseScore]]:
        group, repeat = job
        memory = MemoryStore(arm.memory) if arm.memory != "none" else None
        out = []
        for case in group:
            if arm.kind == "pipeline":
                run = run_pipeline(case.facts, case.message, arm, caller)
            else:
                run = run_case(
                    case.facts, case.message, arm, caller, kb, repeat=repeat, memory=memory
                )
            out.append((run, score_case(case.facts, run)))
        return out

    with ThreadPoolExecutor(max_workers=experiment.concurrency) as pool:
        outcomes = [pair for group in pool.map(one, jobs) for pair in group]
    _write_lines(folder / "runs.jsonl", [r.model_dump_json() for r, _ in outcomes])
    _write_lines(folder / "scores.jsonl", [s.model_dump_json() for _, s in outcomes])
    summary = {
        "arm": arm.name,
        "repeats": experiment.repeats,
        **summarise([s for _, s in outcomes]),
    }
    (folder / "summary.json").write_text(
        json.dumps(summary, indent=1) + "\n", encoding="utf-8", newline="\n"
    )
    return summary


def in_sequences(cases: Sequence[LoadedCase]) -> list[list[LoadedCase]]:
    """Cases grouped so a customer's sequence (E7) runs in order, one group at a time; a case
    outside any sequence is a group of its own. Groups keep the order cases came in."""
    groups: dict[str, list[LoadedCase]] = {}
    for case in cases:
        key = case.facts.sequence_id or f"case:{case.facts.case_id}"
        groups.setdefault(key, []).append(case)
    return [
        sorted(group, key=lambda c: c.facts.sequence_position or 0) for group in groups.values()
    ]


def _write_lines(path: Path, lines: Sequence[str]) -> None:
    path.write_text("".join(line + "\n" for line in lines), encoding="utf-8", newline="\n")


def run_experiment(
    experiment: AgentExperiment,
    caller: ModelCaller,
    results: Path,
    cache_root: Path,
    *,
    cases_dir: Path = CASES_DIR,
    keyword_only: bool = False,
) -> list[dict[str, object]]:
    cases = load_cases(experiment.cases, experiment.case_ids, cases_dir)
    summaries = []
    for arm in experiment.arms:
        if keyword_only:
            kb: KnowledgeBase = KeywordKB()
        else:
            kb = knowledge_base(arm, caller, cache_root, results / arm.name)
        summaries.append(run_arm(experiment, arm, cases, caller, kb, results))
    return summaries


def fixed_sample(cases: Sequence[LoadedCase], size: int = 60, seed: int = 60) -> list[str]:
    """Case IDs for the run to run variation sample: stratified by kind, largest remainder."""
    import random
    from collections import defaultdict

    by_kind: dict[str, list[str]] = defaultdict(list)
    for case in cases:
        by_kind[case.facts.kind].append(case.facts.case_id)
    shares = {kind: size * len(ids) / len(cases) for kind, ids in by_kind.items()}
    counts = {kind: int(share) for kind, share in shares.items()}
    by_remainder = sorted(shares, key=lambda k: (counts[k] - shares[k], k))
    for kind in by_remainder[: size - sum(counts.values())]:
        counts[kind] += 1
    rng = random.Random(seed)
    picked = [
        cid for kind in sorted(by_kind) for cid in rng.sample(sorted(by_kind[kind]), counts[kind])
    ]
    return sorted(picked)
