"""Dated list prices (season6/rates.yaml) and what recorded tokens cost at them.

Results recorded before Season 6 did not keep how many input tokens the provider stored in its
prompt cache, which OpenAI bills above the normal input rate. Their cost is therefore a range:
`low` bills every uncached token at the input rate, `high` bills the uncached tokens of every
prompt long enough to be cached at the cache write rate.
"""

from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date
from pathlib import Path

import yaml
from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator

from lab.config import ConfigError
from lab.economics.usage import Usage

RATES_FILE = Path("season6/rates.yaml")
PER_MILLION = 1_000_000


class _Frozen(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")


class ModelRate(_Frozen):
    input: float = Field(gt=0)
    cached_input: float = Field(ge=0)
    cache_write: float | None = Field(default=None, gt=0)
    output: float = Field(gt=0)
    source: str


class AnnouncedChange(_Frozen):
    model_config = ConfigDict(frozen=True, extra="forbid", populate_by_name=True)

    model: str
    starts: date = Field(alias="from")
    input: float = Field(gt=0)
    cached_input: float = Field(ge=0)
    output: float = Field(gt=0)


class Caching(_Frozen):
    minimum_tokens: int = Field(gt=0)
    minimum_life_minutes: int = Field(gt=0)
    automatic: tuple[str, ...]


class Gpu(_Frozen):
    t4_per_hour: float = Field(gt=0)
    host_per_hour_assumed: float = Field(ge=0)

    @property
    def per_hour(self) -> float:
        return self.t4_per_hour + self.host_per_hour_assumed


@dataclass(frozen=True)
class Cost:
    """US dollars, as a range where the recorded usage leaves one open."""

    low: float
    high: float

    def __add__(self, other: "Cost") -> "Cost":
        return Cost(self.low + other.low, self.high + other.high)

    def scaled(self, factor: float) -> "Cost":
        return Cost(self.low * factor, self.high * factor)

    @property
    def middle(self) -> float:
        return (self.low + self.high) / 2


class Rates(_Frozen):
    checked: date
    currency: str
    models: dict[str, ModelRate]
    announced: tuple[AnnouncedChange, ...] = ()
    batch_share_of_price: float = Field(gt=0, le=1)
    caching: Caching
    gpu: Gpu
    sources: dict[str, str]

    @model_validator(mode="after")
    def _every_price_has_a_source(self) -> "Rates":
        missing = {r.source for r in self.models.values()} - set(self.sources)
        if missing:
            raise ValueError(f"no source link for: {', '.join(sorted(missing))}")
        unknown = {change.model for change in self.announced} - set(self.models)
        if unknown:
            raise ValueError(f"announced change for an unknown model: {', '.join(sorted(unknown))}")
        return self

    def rate(self, model: str) -> ModelRate:
        if model not in self.models:
            raise ConfigError(f"No price for {model}: add it to the rates file with its source")
        return self.models[model]

    def lines(self, usage: Usage) -> dict[str, Cost]:
        """The bill for one usage row, line by line."""
        rate = self.rate(usage.model)
        fresh = usage.fresh_tokens / PER_MILLION
        stores = rate.cache_write is not None and rate.source in self.caching.automatic
        extra = (rate.cache_write or rate.input) - rate.input
        if usage.written_tokens is not None:
            premium = Cost(*(usage.written_tokens / PER_MILLION * extra,) * 2)
        else:
            premium = Cost(0.0, usage.long_fresh_tokens / PER_MILLION * extra if stores else 0.0)
        reasoning = usage.reasoning_tokens / PER_MILLION * rate.output
        answer = (usage.output_tokens - usage.reasoning_tokens) / PER_MILLION * rate.output
        cached = usage.cached_tokens / PER_MILLION * rate.cached_input
        return {
            "input": Cost(fresh * rate.input, fresh * rate.input),
            "cache_write_premium": premium,
            "cached_input": Cost(cached, cached),
            "reasoning": Cost(reasoning, reasoning),
            "answer": Cost(answer, answer),
        }

    def cost(self, usage: Usage | Iterable[Usage]) -> Cost:
        rows = [usage] if isinstance(usage, Usage) else list(usage)
        total = Cost(0.0, 0.0)
        for row in rows:
            for line in self.lines(row).values():
                total += line
        return total


def load_rates(path: Path = RATES_FILE) -> Rates:
    try:
        return Rates.model_validate(yaml.safe_load(path.read_text(encoding="utf-8")))
    except FileNotFoundError as exc:
        raise ConfigError(f"{path} does not exist") from exc
    except (yaml.YAMLError, ValidationError) as exc:
        raise ConfigError(f"{path} is not a valid rates file:\n{exc}") from exc
