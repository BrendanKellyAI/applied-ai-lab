"""How far recorded estimates were from what happened, and a monthly budget as a range."""

from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from statistics import median
from typing import Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field, TypeAdapter, ValidationError

from lab.config import ConfigError

FORECASTS_FILE = Path("season6/forecasts.yaml")
Basis = Literal["dry_run", "earlier_run", "own_pilot"]


class Forecast(BaseModel):
    """One estimate written before a run, and the tokens the run then read."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    run: str
    basis: Basis
    estimated: float = Field(gt=0)
    actual: float = Field(gt=0)
    source: str

    @property
    def ratio(self) -> float:
        return self.actual / self.estimated


@dataclass(frozen=True)
class Spread:
    runs: int
    lowest: float
    median: float
    highest: float


def load_forecasts(path: Path = FORECASTS_FILE) -> tuple[Forecast, ...]:
    try:
        raw = yaml.safe_load(path.read_text(encoding="utf-8"))
        return tuple(TypeAdapter(list[Forecast]).validate_python(raw["runs"]))
    except (FileNotFoundError, KeyError, TypeError, yaml.YAMLError, ValidationError) as exc:
        raise ConfigError(f"{path} is not a valid forecasts file: {exc}") from exc


def spread(forecasts: Sequence[Forecast], basis: Basis) -> Spread:
    ratios = sorted(f.ratio for f in forecasts if f.basis == basis)
    if not ratios:
        raise ValueError(f"no forecast was made from: {basis}")
    return Spread(len(ratios), ratios[0], median(ratios), ratios[-1])


def budget_range(expected: float, s: Spread) -> tuple[float, float]:
    """An expected cost, widened by how far past estimates of the same kind missed."""
    return expected * s.lowest, expected * s.highest
