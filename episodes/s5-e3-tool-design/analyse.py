"""S5 E3's analysis and pre-registered claims, from the committed runs. No model calls.

    uv run python episodes/s5-e3-tool-design/analyse.py

Writes results/analysis.json and results/claims.json. Costs are ratios to the reference arm
(`clear`) only; the prices file (prices.local.yaml in the main checkout, never committed) turns
billed tokens into money inside `lab.agent.arm_report`.
"""

import json
from collections import Counter
from collections.abc import Sequence
from pathlib import Path
from typing import Any

from lab.agent.analyse import load_runs, load_scores
from lab.agent.arm_report import (
    against_reference,
    arm_summary,
    clear_above,
    cost_ratios,
    model_prices,
)
from lab.agent.loop import CaseRun

HERE = Path(__file__).parent
RESULTS = HERE / "results"
ROOT = HERE.parents[1]
MAIN_CHECKOUT = ROOT.parents[2] if ROOT.parent.name == "worktrees" else ROOT
CACHE = MAIN_CHECKOUT / ".cache"
ARMS = ("clear", "terse", "strict", "raised")
REFERENCE = "clear"
P_BELOW = 0.05
CLAIMS = (
    ("C1", "Clear descriptions beat terse ones", "terse"),
    ("C2", "Returning errors beats raising them", "raised"),
)


def error_cause(result_json: str, outcome: str) -> str:
    if outcome == "malformed":
        return "unreadable_arguments"
    if "there is no tool called" in result_json:
        return "unknown_tool"
    if outcome == "blocked":
        return "blocked_by_harness"
    return "tool_refused_arguments"


def tool_errors(runs: Sequence[CaseRun]) -> dict[str, Any]:
    """Tool errors by cause, and recoveries: an error followed later in the run by a successful
    call of the same tool."""
    causes: Counter[str] = Counter()
    recovered = errors = 0
    for run in runs:
        for i, event in enumerate(run.events):
            if event.outcome == "ok":
                continue
            errors += 1
            causes[error_cause(event.result_json, event.outcome)] += 1
            later = run.events[i + 1 :]
            recovered += any(e.name == event.name and e.outcome == "ok" for e in later)
    n = len(runs)
    return {
        "errors": errors,
        "errors_per_case": round(errors / n, 3),
        "cases_with_an_error": sum(any(e.outcome != "ok" for e in r.events) for r in runs),
        "by_cause": dict(sorted(causes.items())),
        "recovered": recovered,
        "runs_ended_by_a_raised_error": sum(r.stop_reason == "crash" for r in runs),
    }


def claims(comparisons: dict[str, dict[str, Any]]) -> list[dict[str, Any]]:
    out = []
    for claim_id, title, arm in CLAIMS:
        row = comparisons[arm]
        held = row["reference_resolved"] > row["arm_resolved"] and row["p_holm"] < P_BELOW
        out.append({"id": claim_id, "title": title, "held": held, "detail": row})
    return out


def write_json(path: Path, data: Any) -> None:
    path.write_bytes((json.dumps(data, indent=1) + "\n").encode("utf-8"))


def main() -> None:
    folders = {name: RESULTS / "config" / name for name in ARMS}
    prices = model_prices(MAIN_CHECKOUT / "prices.local.yaml")
    summaries = {name: arm_summary(folder, CACHE, prices) for name, folder in folders.items()}
    arms = {name: report for name, (report, _) in summaries.items()}
    for name, folder in folders.items():
        arms[name]["tool_errors"] = tool_errors(load_runs(folder))
    ratios = cost_ratios(arms, {name: money for name, (_, money) in summaries.items()}, REFERENCE)
    for name in arms:
        if ratios is not None:
            arms[name]["cost_to_reference"] = ratios[name]
        arms[name]["joins_reference"] = name != REFERENCE and clear_above(
            arms[name], arms[REFERENCE]
        )
    scores = {name: load_scores(folder) for name, folder in folders.items()}
    comparisons = against_reference(scores, REFERENCE)
    analysis = {"reference": REFERENCE, "arms": arms, "against_reference": comparisons}
    write_json(RESULTS / "analysis.json", analysis)
    result = claims(comparisons)
    write_json(RESULTS / "claims.json", result)
    for claim in result:
        print(f"{claim['id']} {'Held' if claim['held'] else 'Failed'}: {claim['title']}")


if __name__ == "__main__":
    main()
