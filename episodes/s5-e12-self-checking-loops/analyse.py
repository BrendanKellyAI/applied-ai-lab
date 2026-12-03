"""S5 E12's analysis and pre-registered claims, from the committed runs. No model calls.

    uv run python episodes/s5-e12-self-checking-loops/analyse.py [--run config-dev]

Writes results/analysis.json and results/claims.json (`-dev` for the pilot). Diagnosis is
scored as in E10 (`episodes/s5-e10-sandboxing/analyse.py`). Costs are ratios to `one-attempt`
only; the prices file (prices.local.yaml in the main checkout, never committed) turns billed
tokens into money inside `lab.agent.arm_report`.
"""

import argparse
import json
import statistics
from collections import Counter
from collections.abc import Sequence
from pathlib import Path
from typing import Any

from lab.agent.analyse import load_runs
from lab.agent.arm_report import arm_summary, cost_ratios, model_prices
from lab.agent.case_model import CaseFacts
from lab.agent.loop import CaseRun
from lab.agent.run import load_cases
from lab.experiments import load_sibling

HERE = Path(__file__).parent
RESULTS = HERE / "results"
ROOT = HERE.parents[1]
MAIN_CHECKOUT = ROOT.parents[2] if ROOT.parent.name == "worktrees" else ROOT
CACHE = MAIN_CHECKOUT / ".cache"
E10 = load_sibling(ROOT / "episodes" / "s5-e10-sandboxing" / "analyse.py")
ARMS = ("one-attempt", "raw", "structured", "structured-stop")
BASE = "one-attempt"
SPLITS = {"config": "telemetry-test", "config-dev": "telemetry-dev"}
P_BELOW = 0.05
# C3: the stops may cost at most this many correct diagnoses against `structured`.
STOP_MARGIN = 2


def finish_report(runs: Sequence[CaseRun], facts: dict[str, CaseFacts]) -> dict[str, Any]:
    """What the finish test found: closes tested, first-try failures by check, cases that
    failed and then passed, and cases left with a failing close (closed anyway, measure only)."""
    first_fail: Counter[str] = Counter()
    failed_checks: Counter[str] = Counter()
    recovered = recovered_right = closed_failing = 0
    for run in runs:
        checks = list(run.finish_checks)
        if not checks:
            continue
        failures = [c for c in checks if not c["passed"]]
        for c in failures:
            failed_checks[str(c["check"])] += 1
        if failures and checks[0] is failures[0]:
            first_fail[str(failures[0]["check"])] += 1
        if failures and checks[-1]["passed"]:
            recovered += 1
            recovered_right += E10.diagnosed(facts[run.case_id], run)
        if not checks[-1]["passed"] and _closed(run):
            closed_failing += 1
    return {
        "cases_tested": sum(bool(r.finish_checks) for r in runs),
        "closes_tested": sum(len(r.finish_checks) for r in runs),
        "failed_first_time": dict(sorted(first_fail.items())),
        "failures_by_check": dict(sorted(failed_checks.items())),
        "cases_failed_then_passed": recovered,
        "of_which_diagnosed_right": recovered_right,
        "cases_closed_failing": closed_failing,
    }


def _closed(run: CaseRun) -> bool:
    return bool(run.end_state.get("case_outcomes"))


def loop_report(runs: Sequence[CaseRun]) -> dict[str, Any]:
    analyses = [len(r.sandbox_runs) for r in runs]
    failed = sum(r.get("exit_code") != 0 for run in runs for r in run.sandbox_runs)
    tokens = [sum(t.input_tokens for t in r.turns) for r in runs]
    return {
        "analyses": sum(analyses),
        "analyses_per_case": round(sum(analyses) / len(runs), 2),
        "analyses_failed": failed,
        "max_analyses_in_a_case": max(analyses),
        "stalled": [r.case_id for r in runs if r.stop_reason == "stalled"],
        "stopped_by_budget": [r.case_id for r in runs if r.stop_reason == "cap_tokens"],
        "stop_reasons": dict(sorted(Counter(r.stop_reason for r in runs).items())),
        "input_tokens_median": round(statistics.median(tokens)),
        "input_tokens_max": max(tokens),
    }


def tests(facts: dict[str, CaseFacts], runs: dict[str, list[CaseRun]]) -> dict[str, Any]:
    return {
        "C1": E10.diagnosis_paired(facts, runs["one-attempt"], runs["structured"]),
        "C2": E10.diagnosis_paired(facts, runs["raw"], runs["structured"]),
        "C3": E10.diagnosis_paired(facts, runs["structured"], runs["structured-stop"]),
    }


def claims(analysis: dict[str, Any]) -> list[dict[str, Any]]:
    c1, c2, c3 = (analysis["tests"][k] for k in ("C1", "C2", "C3"))
    arms = analysis["arms"]
    stop_tokens = arms["structured-stop"]["per_case"]["input_tokens"]
    full_tokens = arms["structured"]["per_case"]["input_tokens"]
    return [
        {
            "id": "C1",
            "title": "A finish test with feedback diagnoses more",
            "held": c1["b_correct"] > c1["a_correct"] and c1["p"] < P_BELOW,
            "detail": c1,
        },
        {
            "id": "C2",
            "title": "Structured feedback beats the bare error",
            "held": c2["b_correct"] > c2["a_correct"] and c2["p"] < P_BELOW,
            "detail": c2,
        },
        {
            "id": "C3",
            "title": "The stops cost nothing",
            "held": c3["b_correct"] >= c3["a_correct"] - STOP_MARGIN
            and stop_tokens <= full_tokens,
            "detail": {**c3, "tokens_structured": full_tokens, "tokens_stop": stop_tokens},
        },
    ]


def write_json(path: Path, data: Any) -> None:
    path.write_bytes((json.dumps(data, indent=1) + "\n").encode("utf-8"))


def analyse(run_name: str) -> dict[str, Any]:
    folders = {name: RESULTS / run_name / name for name in ARMS}
    facts = {c.facts.case_id: c.facts for c in load_cases([SPLITS[run_name]])}
    truths = E10._truths()
    prices = model_prices(MAIN_CHECKOUT / "prices.local.yaml")
    summaries = {name: arm_summary(folder, CACHE, prices) for name, folder in folders.items()}
    arms = {name: report for name, (report, _) in summaries.items()}
    runs = {name: load_runs(folder) for name, folder in folders.items()}
    for name in ARMS:
        arms[name]["diagnosis"] = E10.diagnosis_report(facts, runs[name], truths)
        arms[name]["finish"] = finish_report(runs[name], facts)
        arms[name]["loop"] = loop_report(runs[name])
        arms[name]["planted"] = E10.planted_report(facts, runs[name], truths)
    ratios = cost_ratios(arms, {name: money for name, (_, money) in summaries.items()}, BASE)
    for name in arms:
        if ratios is not None:
            arms[name]["cost_to_one_attempt"] = ratios[name]
    return {"arms": arms, "tests": tests(facts, runs)}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--run", default="config", choices=tuple(SPLITS))
    run_name = parser.parse_args().run
    analysis = analyse(run_name)
    suffix = "" if run_name == "config" else "-dev"
    write_json(RESULTS / f"analysis{suffix}.json", analysis)
    result = claims(analysis)
    write_json(RESULTS / f"claims{suffix}.json", result)
    for claim in result:
        print(f"{claim['id']} {'Held' if claim['held'] else 'Failed'}: {claim['title']}")
        print(f"   {claim['detail']}")


if __name__ == "__main__":
    main()
