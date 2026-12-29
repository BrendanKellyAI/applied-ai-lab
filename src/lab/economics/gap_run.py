"""Estimate, rehearse and run S6 E2's cache gap experiment."""

import time
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import yaml
from pydantic import ValidationError

from lab.adapt.definitions import Definitions
from lab.adapt.items import triage_items
from lab.adapt.prompts import triage_prompt, triage_system
from lab.config import ConfigError
from lab.economics.cache_gap import (
    SECONDS,
    Clock,
    GapPlan,
    InlineExecutor,
    Pair,
    analyse,
    build_pairs,
    check_allowed,
    highest_cost,
    run_pairs,
    write_run,
)
from lab.economics.rates import load_rates
from lab.estimate import default_token_counter
from lab.prices import load_prices
from lab.providers.base import GenerationRequest, GenerationResult
from lab.providers.mock import MockProvider


def load_plan(path: Path) -> GapPlan:
    try:
        return GapPlan.model_validate(yaml.safe_load(path.read_text(encoding="utf-8")))
    except FileNotFoundError as exc:
        raise ConfigError(f"{path} does not exist") from exc
    except (yaml.YAMLError, ValidationError) as exc:
        raise ConfigError(f"{path} is not a valid design:\n{exc}") from exc


def _pairs(plan: GapPlan, tasks: Path, run_id: str) -> list[Pair]:
    """Season 4's longest triage prompt, with training messages no test item uses."""
    system = triage_system("unsure", Definitions.load(tasks / "routes.yaml"))
    messages = [triage_prompt(item) for item in triage_items(tasks, "train")]
    return build_pairs(plan, system, messages, run_id)


def estimate(config: Path, tasks: Path, rates: Path) -> dict[str, Any]:
    plan = load_plan(config)
    pairs = _pairs(plan, tasks, "estimate")
    return highest_cost(pairs, plan, load_rates(rates), default_token_counter())


class _FakeTime:
    """Time that moves only when the run sleeps, so a rehearsal takes seconds."""

    def __init__(self) -> None:
        self._now = 0.0

    def now(self) -> float:
        return self._now

    def sleep(self, seconds: float) -> None:
        self._now += seconds


class _RememberingMock:
    """A mock whose cache forgets a prompt after `life_minutes`."""

    def __init__(self, clock: _FakeTime, life_minutes: float) -> None:
        self._mock, self._clock, self._life = MockProvider(), clock, life_minutes * SECONDS
        self._seen: dict[str, float] = {}

    def generate(self, request: GenerationRequest) -> GenerationResult:
        now, system = self._clock.now(), request.system or ""
        warm = system in self._seen and now - self._seen[system] <= self._life
        self._seen[system] = now
        counts = {
            "input_tokens": 1300,
            "cached_input_tokens": 1152 if warm else 0,
            "cache_write_tokens": 0 if warm else 1300,
        }
        return self._mock.generate(request).model_copy(update=counts)


def rehearse(config: Path, tasks: Path, rates: Path) -> dict[str, Any]:
    """The whole run on a mock whose cache lasts exactly the documented minimum."""
    plan, clock = load_plan(config), _FakeTime()
    provider = _RememberingMock(clock, load_rates(rates).caching.minimum_life_minutes)
    rows = run_pairs(
        _pairs(plan, tasks, "rehearsal"), provider, InlineExecutor(), Clock(clock.now, clock.sleep)
    )
    return analyse(rows, plan)


def run_live(
    config: Path, tasks: Path, rates: Path, prices: Path, env_file: Path
) -> dict[str, Any]:
    from dotenv import load_dotenv

    from lab.providers.registry import available_providers

    plan = load_plan(config)
    folder = config.parent / "results" / "run"
    if (folder / "pairs.jsonl").exists():
        raise ConfigError(f"{folder} already holds a run; move it before making another")
    expected = estimate(config, tasks, rates)
    table = load_prices(prices)
    budget = table.budget_for(plan.experiment) if table else None
    check_allowed(budget, expected["usd_at_most"], plan.experiment)
    load_dotenv(env_file, override=False)
    available = available_providers({plan.provider})
    if available.missing_keys:
        raise ConfigError(f"Missing API keys: {dict(available.missing_keys)}")
    started = datetime.now(UTC)
    run_id = started.strftime("%Y%m%d%H%M%S")
    began = time.monotonic()
    rows = run_pairs(
        _pairs(plan, tasks, run_id),
        available.providers[plan.provider],
        ThreadPoolExecutor(max_workers=plan.max_concurrency),
    )
    minutes = round((time.monotonic() - began) / SECONDS, 1)
    report = {"started_utc": started.isoformat(), "minutes": minutes, **analyse(rows, plan)}
    write_run(folder, rows, report)
    return report
