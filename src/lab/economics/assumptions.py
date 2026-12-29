"""The business inputs a cost calculation needs, each with a value, a low and a high.

Halvard's are invented and committed before any result (season6/case/assumptions.yaml). A reader
copies the file, puts in their own numbers and runs the same calculation.
"""

from collections.abc import Mapping
from datetime import date
from pathlib import Path
from typing import Any

import yaml
from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator

from lab.config import ConfigError

ASSUMPTIONS_FILE = Path("season6/case/assumptions.yaml")


class _Frozen(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")


class Range(_Frozen):
    value: float = Field(ge=0)
    low: float = Field(ge=0)
    high: float = Field(ge=0)
    note: str = ""

    @model_validator(mode="after")
    def _in_order(self) -> "Range":
        if not self.low <= self.value <= self.high:
            raise ValueError(
                f"low, value and high must be in order: {self.low}, {self.value}, {self.high}"
            )
        return self


class FundingRule(_Frozen):
    max_payback_months: float = Field(gt=0)
    min_net_present_value: float
    min_share_of_checks_positive: float = Field(ge=0, le=1)


class Assumptions(_Frozen):
    committed: date
    currency: str
    years: int = Field(gt=0)
    names: dict[str, str]
    # "shared.day_rate", "minutes.approval", "triage.volume" and so on.
    inputs: dict[str, Range]
    funding_rule: FundingRule

    def values(self, overrides: Mapping[str, float] | None = None) -> dict[str, float]:
        changed = dict(overrides or {})
        unknown = set(changed) - set(self.inputs)
        if unknown:
            raise ConfigError(f"Unknown input: {', '.join(sorted(unknown))}")
        return {key: changed.get(key, r.value) for key, r in self.inputs.items()}

    def inputs_for(self, system: str) -> dict[str, Range]:
        """The inputs that can change one system's result."""
        return {k: r for k, r in self.inputs.items() if k.split(".")[0] in ("shared", system)}


def load_assumptions(path: Path = ASSUMPTIONS_FILE) -> Assumptions:
    try:
        raw: dict[str, Any] = yaml.safe_load(path.read_text(encoding="utf-8"))
        shared = dict(raw["shared"])
        years = shared.pop("years")
        systems = {name: dict(parts) for name, parts in raw["systems"].items()}
        names = {name: parts.pop("name") for name, parts in systems.items()}
        groups = {"shared": shared, "minutes": raw["minutes"], **systems}
        return Assumptions(
            committed=raw["committed"],
            currency=raw["currency"],
            years=years,
            names=names,
            inputs={f"{g}.{k}": v for g, parts in groups.items() for k, v in parts.items()},
            funding_rule=raw["funding_rule"],
        )
    except FileNotFoundError as exc:
        raise ConfigError(f"{path} does not exist") from exc
    except KeyError as exc:
        raise ConfigError(f"{path} is missing {exc}") from exc
    except (yaml.YAMLError, ValidationError, AttributeError, TypeError) as exc:
        raise ConfigError(f"{path} is not a valid assumptions file:\n{exc}") from exc
