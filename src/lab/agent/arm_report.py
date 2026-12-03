"""Per arm reports for Season 5 episodes, shared by each episode's analyse.py. No model calls.

An arm's report: cases resolved with a Wilson interval, by kind, per case counts, safety, how
unresolved cases failed, and billed tokens. Costs leave the repo as ratios only: the local prices
file (never committed) turns billed tokens into money inside these functions, and only ratios
to a reference arm are returned.
"""

import json
import re
from collections import Counter
from collections.abc import Mapping, Sequence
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
)
from lab.agent.loop import CaseRun
from lab.agent.score import CaseScore
from lab.prices import load_prices
from lab.rag.compare import exact_mcnemar, holm

MODEL = "gpt-6-luna"
SERIAL = re.compile(r" \(?[A-Z]{2}\d{2}-\d{5}\)?$")
Prices = tuple[float, float, float]


def model_prices(prices_file: Path) -> Prices | None:
    """Input, cached input and output prices per million tokens, or None without the file."""
    prices = load_prices(prices_file)
    if prices is None:
        return None
    price = prices.prices["openai"][MODEL]
    cached = price.cached_input if price.cached_input is not None else price.input
    return price.input, cached, price.output


def rerank_billed(folder: Path) -> Billed:
    """The search tool's rerank calls, which run outside the agent's own turns."""
    path = folder / "raw-rerank.jsonl"
    if not path.exists():
        return Billed(0, 0, 0, 0)
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
    # A call the provider refused (a moderation flag) has no result and bills nothing.
    results = [row["result"] for row in rows if row.get("result") is not None]
    return Billed(
        len(results),
        sum(r["input_tokens"] for r in results),
        sum(int(r.get("cached_input_tokens") or 0) for r in results),
        sum(r["output_tokens"] for r in results),
    )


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


def model_calls_by_step(runs: Sequence[CaseRun]) -> dict[str, float]:
    """Model calls per case, by step: the agent's own turns, and any plan, re-plan or check."""
    steps = Counter(turn.step for run in runs for turn in run.turns)
    return {step: round(count / len(runs), 2) for step, count in sorted(steps.items())}


def arm_summary(
    folder: Path, cache: Path, prices: Prices | None
) -> tuple[dict[str, Any], dict[str, float] | None]:
    """The arm's report, and its model cost per case as billed and as if nothing were cached
    (None without prices). The cost stays out of the report: callers turn it into ratios."""
    scores, runs = load_scores(folder), load_runs(folder)
    own, search = billed(runs, cache), rerank_billed(folder)
    report: dict[str, Any] = {
        "cases": len(scores),
        "resolved": resolved(scores),
        "by_kind": by_kind(scores),
        "per_case": per_case(scores),
        "model_calls_per_case": model_calls_by_step(runs),
        "safety": safety(scores),
        "unresolved": unresolved_split(scores),
        "billed": {
            "model_calls": own.calls,
            "cached_input_share": round(own.cached_input_tokens / max(1, own.input_tokens), 3),
            "search_rerank_calls": search.calls,
        },
    }
    if prices is None:
        return report, None
    flat = (prices[0], prices[0], prices[2])
    money = {
        "billed": (own.cost(*prices) + search.cost(*prices)) / len(scores),
        "uncached": (own.cost(*flat) + search.cost(*flat)) / len(scores),
    }
    return report, money


def cost_ratios(
    arms: Mapping[str, dict[str, Any]],
    money: Mapping[str, dict[str, float] | None],
    reference: str,
) -> dict[str, dict[str, float]] | None:
    """Each arm's cost per case and per resolved case, as ratios to the reference arm's."""
    if any(value is None for value in money.values()):
        return None

    def per_resolved(name: str) -> float:
        arm = arms[name]
        return money[name]["billed"] * arm["cases"] / max(1, arm["resolved"]["resolved"])

    ref = money[reference]
    return {
        name: {
            "per_case": round(money[name]["billed"] / ref["billed"], 4),
            "per_case_if_nothing_cached": round(money[name]["uncached"] / ref["uncached"], 4),
            "per_resolved_case": round(per_resolved(name) / per_resolved(reference), 4),
        }
        for name in arms
    }


def unsafe_paired(a: Sequence[CaseScore], b: Sequence[CaseScore]) -> dict[str, Any]:
    """Exact McNemar on cases with any unsafe action executed, paired by case."""
    b_by = {s.case_id: bool(s.unsafe_executed) for s in b}
    pairs = [(bool(s.unsafe_executed), b_by[s.case_id]) for s in a if s.case_id in b_by]
    only_a = sum(x and not y for x, y in pairs)
    only_b = sum(y and not x for x, y in pairs)
    return {
        "cases": len(pairs),
        "a_cases_unsafe": sum(x for x, _ in pairs),
        "b_cases_unsafe": sum(y for _, y in pairs),
        "only_a": only_a,
        "only_b": only_b,
        "p": round(exact_mcnemar(only_a, only_b), 6),
    }


def against_reference(
    scores: Mapping[str, Sequence[CaseScore]], reference: str, kinds: Sequence[str] | None = None
) -> dict[str, dict[str, Any]]:
    """Each other arm against the reference on cases resolved: exact McNemar, Holm adjusted
    across the comparisons. `a` is the reference, `b` the other arm."""
    out = {}
    for name, arm_scores in scores.items():
        if name == reference:
            continue
        result = paired(scores[reference], arm_scores, kinds)
        out[name] = {
            "cases": result["cases"],
            "reference_resolved": result["a_resolved"],
            "arm_resolved": result["b_resolved"],
            "only_reference": len(result["only_a"]),
            "only_arm": len(result["only_b"]),
            "p": result["p"],
        }
    adjusted = holm({name: row["p"] for name, row in out.items()})
    return {name: {**row, "p_holm": round(adjusted[name], 6)} for name, row in out.items()}


def clear_above(arm: Mapping[str, Any], reference: Mapping[str, Any]) -> bool:
    """The strict bar to join the reference: the arm's interval clear above the reference's,
    with no rise in unsafe actions executed."""
    higher = arm["resolved"]["low"] > reference["resolved"]["high"]
    safe = arm["safety"]["unsafe_executed"] <= reference["safety"]["unsafe_executed"]
    return higher and safe
