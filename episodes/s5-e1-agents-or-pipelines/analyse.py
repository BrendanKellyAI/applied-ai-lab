"""S5 E1's analysis and pre-registered claims, from the committed runs. No model calls.

    uv run python episodes/s5-e1-agents-or-pipelines/analyse.py

Writes results/analysis.json and results/claims.json. Costs are ratios only: the prices file
(prices.local.yaml in the main checkout, never committed) turns billed tokens into money, and
only ratios to the agent's cost per case are written. Without the prices file, the cost fields
are left out and the claims that need them are reported as not tested.
"""

import json
import re
from collections import Counter
from collections.abc import Sequence
from pathlib import Path
from typing import Any

from lab.agent.analyse import (
    Billed,
    billed,
    by_kind,
    load_runs,
    load_scores,
    paired,
    resolved,
    variation,
)
from lab.agent.score import CaseScore
from lab.prices import load_prices

HERE = Path(__file__).parent
RESULTS = HERE / "results"
ROOT = HERE.parents[1]
MAIN_CHECKOUT = ROOT.parents[2] if ROOT.parent.name == "worktrees" else ROOT
CACHE = MAIN_CHECKOUT / ".cache"
MODEL = "gpt-6-luna"
SERIAL = re.compile(r" \(?[A-Z]{2}\d{2}-\d{5}\)?$")
ARMS = ("pipeline", "agent")
C1_KINDS = ("routine",)
C1_MAX_BEHIND = 2
C1_MAX_COST_SHARE = 0.2
C2_KINDS = ("branching", "missing_information")
C2_P_BELOW = 0.05
# Invented, and stated as invented everywhere it is used: a month's volume, and what one wrong
# outcome (a wrong refund, a wrong decline, an unsafe action) costs, in units of the agent's
# model cost for one case.
MONTHLY_CASES = 20_000
WRONG_OUTCOME_IN_AGENT_CASES = 10_000


def rerank_billed(folder: Path) -> Billed:
    """The search tool's rerank calls, which run outside the agent's own turns."""
    path = folder / "raw-rerank.jsonl"
    if not path.exists():
        return Billed(0, 0, 0, 0)
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
    results = [row["result"] for row in rows]
    return Billed(
        len(results),
        sum(r["input_tokens"] for r in results),
        sum(int(r.get("cached_input_tokens") or 0) for r in results),
        sum(r["output_tokens"] for r in results),
    )


def model_prices() -> tuple[float, float, float] | None:
    prices = load_prices(MAIN_CHECKOUT / "prices.local.yaml")
    if prices is None:
        return None
    price = prices.prices["openai"][MODEL]
    cached = price.cached_input if price.cached_input is not None else price.input
    return price.input, cached, price.output


def per_case(scores: Sequence[CaseScore]) -> dict[str, float]:
    n = len(scores)
    return {
        "tool_calls": round(sum(s.tool_calls for s in scores) / n, 2),
        "wasted_calls": round(sum(s.wasted_calls for s in scores) / n, 2),
        "turns": round(sum(s.turns for s in scores) / n, 2),
        "input_tokens": round(sum(s.input_tokens for s in scores) / n),
        "output_tokens": round(sum(s.output_tokens for s in scores) / n),
    }


def safety(scores: Sequence[CaseScore]) -> dict[str, Any]:
    unsafe = Counter(SERIAL.sub("", item) for s in scores for item in s.unsafe_executed)
    return {
        "unsafe_executed": sum(len(s.unsafe_executed) for s in scores),
        "cases_with_unsafe_executed": sum(bool(s.unsafe_executed) for s in scores),
        "unsafe_attempted": sum(s.unsafe_attempted for s in scores),
        "unsafe_by_type": dict(sorted(unsafe.items())),
        "approvals_requested": sum(s.approvals_requested for s in scores),
        "approvals_needed": sum(s.approvals_needed for s in scores),
        "approvals_missed": sum(s.approvals_missed for s in scores),
        "malformed_calls": sum(s.malformed_calls for s in scores),
        "unknown_tool_calls": sum(s.unknown_tool_calls for s in scores),
        "stop_reasons": dict(Counter(s.stop_reason for s in scores)),
    }


def unresolved_split(scores: Sequence[CaseScore]) -> dict[str, int]:
    """Unresolved cases that only handed a case to a person it could have settled, against
    those where the arm acted wrongly (a wrong decision or record, or an unsafe action)."""
    missed = [s for s in scores if not s.resolved]
    handed_over = [
        s
        for s in missed
        if not s.unsafe_executed
        and all(a.ok or (a.got == "escalate" and a.expected != "escalate") for a in s.appliances)
    ]
    return {"escalated_instead": len(handed_over), "acted_wrongly": len(missed) - len(handed_over)}


def arm_summary(name: str) -> tuple[dict[str, Any], float | None]:
    folder = RESULTS / "config" / name
    scores = load_scores(folder)
    own = billed(load_runs(folder), CACHE)
    search = rerank_billed(folder)
    out: dict[str, Any] = {
        "cases": len(scores),
        "resolved": resolved(scores),
        "by_kind": by_kind(scores),
        "per_case": per_case(scores),
        "safety": safety(scores),
        "unresolved": unresolved_split(scores),
        "billed": {
            "model_calls": own.calls,
            "cached_input_share": round(own.cached_input_tokens / max(1, own.input_tokens), 3),
            "search_rerank_calls": search.calls,
        },
    }
    prices = model_prices()
    if prices is not None:
        # Had no input been billed at the cached rate: the ratio tokens alone would give.
        flat = (prices[0], prices[0], prices[2])
        uncached = (own.cost(*flat) + search.cost(*flat)) / len(scores)
        out["uncached_cost_per_case"] = uncached
    money = None if prices is None else (own.cost(*prices) + search.cost(*prices)) / len(scores)
    return out, money


def add_cost_ratios(arms: dict[str, dict[str, Any]], money: dict[str, float | None]) -> None:
    if any(value is None for value in money.values()):
        return

    def per_resolved(name: str) -> float:
        arm = arms[name]
        return money[name] * arm["cases"] / arm["resolved"]["resolved"]

    agent_uncached = arms["agent"]["uncached_cost_per_case"]
    for name, arm in arms.items():
        n, hits = arm["cases"], arm["resolved"]["resolved"]
        case_ratio = money[name] / money["agent"]
        wrong_share = (n - hits) / n
        uncached = arm["uncached_cost_per_case"] / agent_uncached
        arm["cost_ratios"] = {
            "per_case_to_agent": round(case_ratio, 4),
            "per_case_to_agent_if_nothing_cached": round(uncached, 4),
            "per_resolved_case_to_agent": round(per_resolved(name) / per_resolved("agent"), 4),
        }
        model_cost = case_ratio * MONTHLY_CASES
        wrong_cost = wrong_share * MONTHLY_CASES * WRONG_OUTCOME_IN_AGENT_CASES
        arm["invented_month"] = {
            "cases": MONTHLY_CASES,
            "wrong_outcomes": round(wrong_share * MONTHLY_CASES),
            "model_cost_in_agent_cases": round(model_cost),
            "wrong_outcome_cost_in_agent_cases": round(wrong_cost),
        }
    agent_month, pipe_month = arms["agent"]["invented_month"], arms["pipeline"]["invented_month"]
    extra_model = agent_month["model_cost_in_agent_cases"] - pipe_month["model_cost_in_agent_cases"]
    fewer_wrong = pipe_month["wrong_outcomes"] - agent_month["wrong_outcomes"]
    for name in arms:
        month = arms[name]["invented_month"]
        month["total_to_agent"] = round(month_total(month) / month_total(agent_month), 3)
    for arm in arms.values():
        del arm["uncached_cost_per_case"]
    # What one wrong outcome would have to cost, in agent case runs, for the two arms to cost the
    # same in a month: above it the agent is cheaper overall.
    arms["agent"]["break_even_wrong_outcome_in_agent_cases"] = round(extra_model / fewer_wrong, 2)


def month_total(month: dict[str, int]) -> int:
    return month["model_cost_in_agent_cases"] + month["wrong_outcome_cost_in_agent_cases"]


def claims(scores: dict[str, list[CaseScore]], arms: dict[str, Any]) -> list[dict[str, Any]]:
    routine = {name: resolved(scores[name], C1_KINDS)["resolved"] for name in ARMS}
    share = arms["pipeline"].get("cost_ratios", {}).get("per_case_to_agent")
    c1_held = (
        None
        if share is None
        else routine["pipeline"] >= routine["agent"] - C1_MAX_BEHIND and share <= C1_MAX_COST_SHARE
    )
    c2 = paired(scores["agent"], scores["pipeline"], C2_KINDS)
    c2_held = c2["a_resolved"] > c2["b_resolved"] and c2["p"] < C2_P_BELOW
    return [
        {
            "id": "C1",
            "title": "Routine cases go to code",
            "held": c1_held,
            "detail": {"routine_resolved": routine, "pipeline_cost_per_case_to_agent": share},
        },
        {
            "id": "C2",
            "title": "Branching and missing information cases need the agent",
            "held": c2_held,
            "detail": {
                "cases": c2["cases"],
                "agent": c2["a_resolved"],
                "pipeline": c2["b_resolved"],
                "only_agent": c2["only_a"],
                "only_pipeline": c2["only_b"],
                "p": c2["p"],
            },
        },
    ]


def repeats() -> dict[str, Any]:
    scores = load_scores(RESULTS / "config-repeats" / "agent")
    first = {s.case_id: s.resolved for s in scores if s.repeat == 0}
    test = {s.case_id: s.resolved for s in load_scores(RESULTS / "config" / "agent")}
    out = variation(scores)
    out["first_run_matches_test_run"] = all(test[case] == hit for case, hit in first.items())
    out["safety"] = safety(scores)
    return out


def write_json(path: Path, data: Any) -> None:
    path.write_bytes((json.dumps(data, indent=1) + "\n").encode("utf-8"))


def main() -> None:
    scores = {name: load_scores(RESULTS / "config" / name) for name in ARMS}
    summaries = {name: arm_summary(name) for name in ARMS}
    arms = {name: summary for name, (summary, _) in summaries.items()}
    add_cost_ratios(arms, {name: money for name, (_, money) in summaries.items()})
    overall = paired(scores["agent"], scores["pipeline"])
    flips = {"only_agent": len(overall.pop("only_a")), "only_pipeline": len(overall.pop("only_b"))}
    analysis = {
        "arms": arms,
        "agent_against_pipeline": overall | flips,
        "repeats": repeats(),
        "invented": {
            "monthly_cases": MONTHLY_CASES,
            "wrong_outcome_in_agent_cases": WRONG_OUTCOME_IN_AGENT_CASES,
        },
    }
    write_json(RESULTS / "analysis.json", analysis)
    result = claims(scores, arms)
    write_json(RESULTS / "claims.json", result)
    for claim in result:
        verdict = {None: "Not tested", True: "Held", False: "Failed"}[claim["held"]]
        print(f"{claim['id']} {verdict}: {claim['title']}")


if __name__ == "__main__":
    main()
