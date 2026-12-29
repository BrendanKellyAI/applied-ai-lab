"""S6 E2: does a repeated prompt still get the cached price after a wait?

Each prompt starts with its own reference number, so no two pairs share a cached prefix. Every
pair is sent once, left alone for its gap, then sent again with a different customer message.
The response cache is never used: a replayed answer would carry the old cached token count.
"""

import json
import time
from collections.abc import Callable, Sequence
from concurrent.futures import Executor, Future
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Protocol

from pydantic import BaseModel, ConfigDict, Field

from lab.config import ConfigError
from lab.economics.rates import PER_MILLION, Rates
from lab.economics.usage import CACHE_MINIMUM
from lab.providers.base import GenerationRequest, GenerationResult, ProviderError
from lab.scoring import wilson_interval

SECONDS = 60


class Generates(Protocol):
    def generate(self, request: GenerationRequest) -> GenerationResult: ...


class GapPlan(BaseModel):
    """The pre-registered design (episodes/s6-e2-prompt-caching/config.yaml)."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    experiment: str
    provider: str
    model: str
    gaps_minutes: tuple[float, ...] = Field(min_length=1)
    pairs_per_gap: int = Field(gt=0)
    max_output_tokens: int = Field(gt=0)
    max_concurrency: int = Field(gt=0, le=16)
    # The claim covers these gaps; the others are reported without a prediction.
    claimed_gaps_minutes: tuple[float, ...]
    claimed_hit_rate: float = Field(gt=0, le=1)


@dataclass(frozen=True)
class Pair:
    id: str
    gap_minutes: float
    first: GenerationRequest
    second: GenerationRequest


@dataclass(frozen=True)
class Clock:
    now: Callable[[], float] = time.monotonic
    sleep: Callable[[float], None] = time.sleep


def build_pairs(plan: GapPlan, system: str, messages: Sequence[str], run_id: str) -> list[Pair]:
    """Gaps are interleaved, so no gap has all the early or all the late prompts."""
    total = len(plan.gaps_minutes) * plan.pairs_per_gap
    if len(messages) < 2 * total:
        raise ConfigError(f"{total} pairs need {2 * total} messages; found {len(messages)}")

    def request(pair: int, message: str) -> GenerationRequest:
        return GenerationRequest(
            provider=plan.provider,
            model=plan.model,
            system=f"Desk reference {run_id}-{pair:04d}.\n\n{system}",
            prompt=message,
            max_output_tokens=plan.max_output_tokens,
            reasoning="off",
        )

    return [
        Pair(
            id=f"{run_id}-{n:04d}",
            gap_minutes=plan.gaps_minutes[n % len(plan.gaps_minutes)],
            first=request(n, messages[2 * n]),
            second=request(n, messages[2 * n + 1]),
        )
        for n in range(total)
    ]


def highest_cost(
    pairs: Sequence[Pair], plan: GapPlan, rates: Rates, count: Callable[[str], int]
) -> dict[str, float]:
    """As if nothing were ever read from the cache and every answer ran to its limit."""
    requests = [r for p in pairs for r in (p.first, p.second)]
    tokens = [count(f"{r.system}\n{r.prompt}") for r in requests]
    shortest = min(count(p.first.system or "") for p in pairs)
    if shortest < rates.caching.minimum_tokens:
        raise ConfigError(
            f"The shared part is {shortest} tokens; caching needs {rates.caching.minimum_tokens}"
        )
    rate = rates.rate(plan.model)
    output = len(requests) * plan.max_output_tokens
    usd = (sum(tokens) * (rate.cache_write or rate.input) + output * rate.output) / PER_MILLION
    return {
        "calls": len(requests),
        "input_tokens": sum(tokens),
        "shortest_shared_part": shortest,
        "most_output_tokens": output,
        "usd_at_most": round(usd, 4),
        "minutes": max(plan.gaps_minutes),
    }


def check_allowed(budget: float | None, usd_at_most: float, experiment: str) -> None:
    if budget is None:
        raise ConfigError(f"Refusing: set budgets.{experiment} in prices.local.yaml once approved")
    if usd_at_most > budget:
        raise ConfigError(f"Refusing: up to ${usd_at_most:.4f}, over the budget of ${budget:.4f}")


class InlineExecutor(Executor):
    """Runs each call at once, on the calling thread, so simulated time stays in order."""

    def submit[**P, T](self, fn: Callable[P, T], /, *args: P.args, **kwargs: P.kwargs) -> Future[T]:
        future: Future[T] = Future()
        try:
            future.set_result(fn(*args, **kwargs))
        except Exception as exc:  # handed to the caller by `future.result()`, as a pool would
            future.set_exception(exc)
        return future


def _send(provider: Generates, request: GenerationRequest, clock: Clock) -> dict[str, Any]:
    started = clock.now()
    counts: dict[str, Any] = {"error": None}
    try:
        result = provider.generate(request)
        counts |= {
            "error": result.error,
            "input_tokens": result.input_tokens,
            "cached_tokens": result.cached_input_tokens,
            "written_tokens": result.cache_write_tokens,
            "output_tokens": result.output_tokens,
        }
    except ProviderError as exc:
        # Not retried: a second attempt could itself fill or refresh the cache.
        counts["error"] = type(exc).__name__
    return {**counts, "started": started, "finished": clock.now()}


def run_pairs(
    pairs: Sequence[Pair],
    provider: Generates,
    executor: Executor,
    clock: Clock | None = None,
) -> list[dict[str, Any]]:
    """Send every first prompt, then each second one when its own gap has passed."""
    clock = clock or Clock()
    with executor as pool:
        opened = [(p, pool.submit(_send, provider, p.first, clock)) for p in pairs]
        waiting = sorted(
            ((f.result()["finished"] + p.gap_minutes * SECONDS, p, f.result()) for p, f in opened),
            key=lambda row: (row[0], row[1].id),
        )
        closed: list[tuple[Pair, dict[str, Any], Future[dict[str, Any]]]] = []
        for due, pair, first in waiting:
            if first["error"]:
                continue
            clock.sleep(max(0.0, due - clock.now()))
            closed.append((pair, first, pool.submit(_send, provider, pair.second, clock)))
        done = {p.id: (first, future.result()) for p, first, future in closed}
    return [_row(p, *(done.get(p.id) or (f.result(), None))) for p, f in opened]


def _row(pair: Pair, first: dict[str, Any], second: dict[str, Any] | None) -> dict[str, Any]:
    def counts(call: dict[str, Any] | None) -> dict[str, Any] | None:
        if call is None:
            return None
        return {k: v for k, v in call.items() if k not in ("started", "finished")}

    waited = None if second is None else (second["started"] - first["finished"]) / SECONDS
    return {
        "pair": pair.id,
        "gap_minutes": pair.gap_minutes,
        "waited_minutes": None if waited is None else round(waited, 2),
        "first": counts(first),
        "second": counts(second),
    }


def _complete(row: dict[str, Any]) -> bool:
    return all(row[k] is not None and not row[k]["error"] for k in ("first", "second"))


def _hit(call: dict[str, Any]) -> bool:
    return (call["cached_tokens"] or 0) >= CACHE_MINIMUM


def analyse(rows: Sequence[dict[str, Any]], plan: GapPlan) -> dict[str, Any]:
    complete = [r for r in rows if _complete(r)]
    fresh_first = sum(not _hit(r["first"]) for r in complete)
    gaps = {}
    for gap in plan.gaps_minutes:
        mine = [r for r in complete if r["gap_minutes"] == gap]
        hits = sum(_hit(r["second"]) for r in mine)
        rate, low, high = wilson_interval(hits, len(mine)) if mine else (0.0, 0.0, 1.0)
        waits = sorted(r["waited_minutes"] for r in mine)
        gaps[f"{gap:g}"] = {
            "pairs": len(mine),
            "read_from_cache": hits,
            "rate": round(rate, 3),
            "low": round(low, 3),
            "high": round(high, 3),
            "waited_minutes": [waits[0], waits[-1]] if waits else None,
        }
    # A first prompt already in the cache would mean the pairs were not separate.
    valid = bool(complete) and fresh_first == len(complete)
    enough = all(
        gaps[f"{g:g}"]["pairs"] >= 0.9 * plan.pairs_per_gap for g in plan.claimed_gaps_minutes
    )
    held = all(gaps[f"{g:g}"]["rate"] >= plan.claimed_hit_rate for g in plan.claimed_gaps_minutes)
    return {
        "pairs_sent": len(rows),
        "pairs_complete": len(complete),
        "first_prompts_not_cached": fresh_first,
        "valid": valid and enough,
        "claim_held": held if valid and enough else None,
        "gaps": gaps,
    }


def write_run(folder: Path, rows: Sequence[dict[str, Any]], analysis: dict[str, Any]) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    lines = "".join(json.dumps(r) + "\n" for r in rows)
    (folder / "pairs.jsonl").write_text(lines, encoding="utf-8", newline="\n")
    text = json.dumps(analysis, indent=1) + "\n"
    (folder / "analysis.json").write_text(text, encoding="utf-8", newline="\n")
