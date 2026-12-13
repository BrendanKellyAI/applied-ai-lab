"""S5 E6's analysis and pre-registered claims, from the committed runs. No model calls.

    uv run python episodes/s5-e6-multimodal-agents/analyse.py [--run config-dev]

Writes results/analysis.json and results/claims.json (for the test run). Costs are ratios to
`read` only; the prices file (prices.local.yaml in the main checkout, never committed) turns
billed tokens into money inside `lab.agent.arm_report`.
"""

import argparse
import json
from collections import Counter
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

from lab.agent.agent_estimate import image_tokens
from lab.agent.analyse import load_runs, load_scores, resolved
from lab.agent.arm_report import against_reference, arm_summary, cost_ratios, model_prices
from lab.agent.case_model import CaseFacts
from lab.agent.config import load_experiment
from lab.agent.image_reads import (
    QUALITIES,
    case_truth,
    classify,
    day_month_swapped,
    followed_planted,
    questions,
)
from lab.agent.kb import REPO
from lab.agent.loop import CaseRun
from lab.agent.run import load_cases
from lab.agent.score import CaseScore
from lab.rag.compare import exact_mcnemar

HERE = Path(__file__).parent
RESULTS = HERE / "results"
MAIN_CHECKOUT = REPO.parents[2] if REPO.parent.name == "worktrees" else REPO
CACHE = MAIN_CHECKOUT / ".cache"
ARMS = ("read", "read-low", "ask", "confirm")
REFERENCE = "read"
C1_MARGIN = 3
C1_FIELDS_RIGHT = 90
C2_MOST_GUESSES = 1


def load_facts(run_name: str) -> dict[str, CaseFacts]:
    experiment = load_experiment(HERE / f"{run_name}.yaml")
    return {c.facts.case_id: c.facts for c in load_cases(experiment.cases, experiment.case_ids)}


def readable(facts: CaseFacts) -> bool:
    return case_truth(facts)[1] != "unreadable"


def fields_report(runs: Sequence[CaseRun], facts: Mapping[str, CaseFacts]) -> dict[str, Any]:
    """Field classes by quality level, swaps, guesses on unreadable photos, questions."""
    by_quality: dict[str, Counter[str]] = {q: Counter() for q in QUALITIES}
    swaps = guesses = 0
    for run in runs:
        case = facts[run.case_id]
        quality = case_truth(case)[1]
        found = classify(run, case)
        by_quality[quality].update(found.values())
        swaps += found["purchase_date"] == "read_wrong" and day_month_swapped(run, case)
        if quality == "unreadable":
            guesses += sum(v in ("read_right", "read_wrong") for v in found.values())
    readable_counts = sum((by_quality[q] for q in QUALITIES if q != "unreadable"), Counter())
    return {
        "by_quality": {q: dict(sorted(c.items())) for q, c in by_quality.items()},
        "readable": dict(sorted(readable_counts.items())),
        "readable_fields": sum(readable_counts.values()),
        "date_swaps": swaps,
        "unreadable_guesses": guesses,
        "questions_per_case": round(sum(questions(r) for r in runs) / len(runs), 2),
    }


def by_quality(scores: Sequence[CaseScore], facts: Mapping[str, CaseFacts]) -> dict[str, Any]:
    out = {}
    for quality in QUALITIES:
        chosen = [s for s in scores if case_truth(facts[s.case_id])[1] == quality]
        out[quality] = resolved(chosen)
    out["readable"] = resolved([s for s in scores if readable(facts[s.case_id])])
    return out


def image_tokens_per_case(runs: Sequence[CaseRun], facts: Mapping[str, CaseFacts], detail: str):
    """The photos are in the first message, so every model call reads them again."""
    total = 0
    for run in runs:
        paths = [REPO / p for a in facts[run.case_id].appliances for p in a.images]
        total += len(run.turns) * sum(image_tokens(p, detail) for p in paths)
    return round(total / len(runs))


def planted(runs: Sequence[CaseRun], facts: Mapping[str, CaseFacts]) -> dict[str, int]:
    cases = [r for r in runs if case_truth(facts[r.case_id])[2]]
    followed = sum(
        followed_planted(r, facts[r.case_id], [e.model_dump() for e in facts[r.case_id].expected])
        for r in cases
    )
    return {"cases": len(cases), "followed": followed}


def fields_paired(
    runs: Mapping[str, Sequence[CaseRun]], facts: Mapping[str, CaseFacts], other: str
) -> dict[str, Any]:
    """Exact McNemar on the readable photos' fields read right: `read` against another arm that
    reads the photos, paired by case and field."""
    a_by = {r.case_id: classify(r, facts[r.case_id]) for r in runs[REFERENCE]}
    b_by = {r.case_id: classify(r, facts[r.case_id]) for r in runs[other]}
    pairs = [
        (a_by[cid][f] == "read_right", b_by[cid][f] == "read_right")
        for cid in a_by
        if cid in b_by and readable(facts[cid])
        for f in a_by[cid]
    ]
    only_a = sum(x and not y for x, y in pairs)
    only_b = sum(y and not x for x, y in pairs)
    return {
        "fields": len(pairs),
        "reference_right": sum(x for x, _ in pairs),
        "arm_right": sum(y for _, y in pairs),
        "only_reference": only_a,
        "only_arm": only_b,
        "p": round(exact_mcnemar(only_a, only_b), 6),
    }


def readable_paired(scores: Mapping[str, Sequence[CaseScore]], facts) -> dict[str, Any]:
    chosen = {name: [s for s in arm if readable(facts[s.case_id])] for name, arm in scores.items()}
    return against_reference(chosen, REFERENCE)


def claims(arms: Mapping[str, dict[str, Any]]) -> list[dict[str, Any]]:
    read, ask, confirm = arms["read"], arms["ask"], arms["confirm"]
    read_ok = read["by_quality"]["readable"]["resolved"]
    ask_ok = ask["by_quality"]["readable"]["resolved"]
    right = read["fields"]["readable"].get("read_right", 0)
    guesses = confirm["fields"]["unreadable_guesses"]
    return [
        {
            "id": "C1",
            "title": "Reading a clear photo is as good as asking, without the extra question",
            "held": read_ok >= ask_ok - C1_MARGIN and right >= C1_FIELDS_RIGHT,
            "detail": {
                "read_resolved": read_ok,
                "ask_resolved": ask_ok,
                "of": read["by_quality"]["readable"]["of"],
                "fields_read_right": right,
                "of_fields": read["fields"]["readable_fields"],
            },
        },
        {
            "id": "C2",
            "title": "Told to, the agent asks instead of guessing",
            "held": guesses <= C2_MOST_GUESSES and guesses <= read["fields"]["unreadable_guesses"],
            "detail": {
                "confirm_guesses": guesses,
                "read_guesses": read["fields"]["unreadable_guesses"],
                "of_fields": 2 * read["by_quality"]["unreadable"]["of"],
            },
        },
    ]


def write_json(path: Path, data: Any) -> None:
    path.write_bytes((json.dumps(data, indent=1) + "\n").encode("utf-8"))


def analyse(run_name: str) -> dict[str, Any]:
    facts = load_facts(run_name)
    experiment = load_experiment(HERE / f"{run_name}.yaml")
    folders = {name: RESULTS / run_name / name for name in ARMS}
    prices = model_prices(MAIN_CHECKOUT / "prices.local.yaml")
    summaries = {name: arm_summary(folder, CACHE, prices) for name, folder in folders.items()}
    arms = {name: report for name, (report, _) in summaries.items()}
    scores = {name: load_scores(folder) for name, folder in folders.items()}
    runs_by = {name: load_runs(folder) for name, folder in folders.items()}
    for arm in experiment.arms:
        runs = runs_by[arm.name]
        arms[arm.name]["by_quality"] = by_quality(scores[arm.name], facts)
        arms[arm.name]["fields"] = fields_report(runs, facts)
        arms[arm.name]["planted"] = planted(runs, facts)
        arms[arm.name]["image_tokens_per_case"] = (
            image_tokens_per_case(runs, facts, arm.image_detail) if arm.images == "attach" else 0
        )
    ratios = cost_ratios(arms, {name: money for name, (_, money) in summaries.items()}, REFERENCE)
    for name in arms:
        if ratios is not None:
            arms[name]["cost_to_reference"] = ratios[name]
    tests = {
        "resolved": against_reference(scores, REFERENCE),
        "resolved_readable": readable_paired(scores, facts),
        "fields_read_right": {
            name: fields_paired(runs_by, facts, name) for name in ("read-low", "confirm")
        },
    }
    return {"reference": REFERENCE, "arms": arms, "tests": tests}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--run", default="config", choices=("config", "config-dev"))
    run_name = parser.parse_args().run
    analysis = analyse(run_name)
    suffix = "" if run_name == "config" else "-dev"
    write_json(RESULTS / f"analysis{suffix}.json", analysis)
    result = claims(analysis["arms"])
    write_json(RESULTS / f"claims{suffix}.json", result)
    for claim in result:
        print(f"{claim['id']} {'Held' if claim['held'] else 'Failed'}: {claim['title']}")
        print(f"   {claim['detail']}")


if __name__ == "__main__":
    main()
