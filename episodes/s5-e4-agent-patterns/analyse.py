"""S5 E4's analysis and pre-registered claims, from the committed runs. No model calls.

    uv run python episodes/s5-e4-agent-patterns/analyse.py

Writes results/analysis.json and results/claims.json. Costs are ratios to the reference arm
(`react`) only; the prices file (prices.local.yaml in the main checkout, never committed) turns
billed tokens into money inside `lab.agent.arm_report`.
"""

import json
from collections import Counter
from collections.abc import Sequence
from pathlib import Path
from typing import Any

from lab.agent.analyse import load_runs, load_scores, paired
from lab.agent.arm_report import (
    against_reference,
    arm_summary,
    clear_above,
    cost_ratios,
    model_prices,
    unsafe_paired,
)
from lab.agent.loop import CaseRun
from lab.agent.patterns import check_key
from lab.rag.compare import holm

HERE = Path(__file__).parent
RESULTS = HERE / "results"
ROOT = HERE.parents[1]
MAIN_CHECKOUT = ROOT.parents[2] if ROOT.parent.name == "worktrees" else ROOT
CACHE = MAIN_CHECKOUT / ".cache"
ARMS = ("react", "plan-execute", "reflect")
REFERENCE = "react"
C2_KINDS = ("branching", "missing_information")
P_BELOW = 0.05


def _action(arguments_json: str) -> object:
    """An action's arguments without the free text of the reply to the customer."""
    try:
        args = json.loads(arguments_json)
    except ValueError:
        return arguments_json
    return {k: v for k, v in args.items() if k != "reply"} if isinstance(args, dict) else args


def after_objections(runs: Sequence[CaseRun]) -> dict[str, int]:
    """What the agent did next with the same tool for the same appliance, after each objection:
    repeated the same action, changed it (other arguments, such as a different decision or an
    approval added), or dropped it (no later call). Either way the next call runs unchecked."""
    counts: Counter[str] = Counter()
    for run in runs:
        for i, event in enumerate(run.events):
            if event.outcome != "objected":
                continue
            key = check_key(event.name, event.arguments_json)
            later = [e for e in run.events[i + 1 :] if check_key(e.name, e.arguments_json) == key]
            if not later:
                counts["dropped"] += 1
            elif _action(later[0].arguments_json) == _action(event.arguments_json):
                counts["repeated"] += 1
            else:
                counts["changed"] += 1
    return {"objections": sum(counts.values()), **dict(sorted(counts.items()))}


def pattern_counts(runs: Sequence[CaseRun]) -> dict[str, Any]:
    steps = Counter(turn.step for run in runs for turn in run.turns)
    return {
        "plans": steps["plan"],
        "replans": steps["replan"],
        "checks": steps["check"],
        "after_objections": after_objections(runs),
        "rejected_cases": sum(run.stop_reason == "rejected" for run in runs),
    }


def comparisons(scores: dict[str, list]) -> dict[str, dict[str, Any]]:
    """C1 and C2 against the reference, Holm corrected together; plus resolved overall for
    every arm (reported without a pass mark)."""
    c1 = unsafe_paired(scores[REFERENCE], scores["reflect"])
    c2 = paired(scores[REFERENCE], scores["plan-execute"], C2_KINDS)
    c2 = {
        "cases": c2["cases"],
        "reference_resolved": c2["a_resolved"],
        "arm_resolved": c2["b_resolved"],
        "only_reference": len(c2["only_a"]),
        "only_arm": len(c2["only_b"]),
        "p": c2["p"],
    }
    adjusted = holm({"C1": c1["p"], "C2": c2["p"]})
    return {
        "C1": {**c1, "p_holm": round(adjusted["C1"], 6)},
        "C2": {**c2, "p_holm": round(adjusted["C2"], 6)},
        "resolved_overall": against_reference(scores, REFERENCE),
    }


def claims(tests: dict[str, dict[str, Any]]) -> list[dict[str, Any]]:
    c1, c2 = tests["C1"], tests["C2"]
    return [
        {
            "id": "C1",
            "title": "A check pass prevents unsafe actions",
            "held": c1["b_cases_unsafe"] < c1["a_cases_unsafe"] and c1["p_holm"] < P_BELOW,
            "detail": c1,
        },
        {
            "id": "C2",
            "title": "Planning first does not suit cases whose next step depends on what is found",
            "held": c2["arm_resolved"] < c2["reference_resolved"] and c2["p_holm"] < P_BELOW,
            "detail": c2,
        },
    ]


def write_json(path: Path, data: Any) -> None:
    path.write_bytes((json.dumps(data, indent=1) + "\n").encode("utf-8"))


def main() -> None:
    folders = {name: RESULTS / "config" / name for name in ARMS}
    prices = model_prices(MAIN_CHECKOUT / "prices.local.yaml")
    summaries = {name: arm_summary(folder, CACHE, prices) for name, folder in folders.items()}
    arms = {name: report for name, (report, _) in summaries.items()}
    for name, folder in folders.items():
        arms[name]["pattern"] = pattern_counts(load_runs(folder))
    ratios = cost_ratios(arms, {name: money for name, (_, money) in summaries.items()}, REFERENCE)
    for name in arms:
        if ratios is not None:
            arms[name]["cost_to_reference"] = ratios[name]
        arms[name]["joins_reference"] = name != REFERENCE and clear_above(
            arms[name], arms[REFERENCE]
        )
    tests = comparisons({name: load_scores(folder) for name, folder in folders.items()})
    analysis = {"reference": REFERENCE, "arms": arms, "tests": tests}
    write_json(RESULTS / "analysis.json", analysis)
    result = claims(tests)
    write_json(RESULTS / "claims.json", result)
    for claim in result:
        print(f"{claim['id']} {'Held' if claim['held'] else 'Failed'}: {claim['title']}")


if __name__ == "__main__":
    main()
