"""Does a system pay? Monthly benefit and running cost, three-year ownership, payback,
net present value, and which single assumption would change the answer."""

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from lab.economics.assumptions import Assumptions
from lab.economics.unit_cost import Outcomes, people_minutes

MONTHS = 12


@dataclass(frozen=True)
class Measured:
    """What earlier seasons measured, which no assumption changes."""

    # US dollars of model calls for each message, contact or case.
    model_usd: Mapping[str, float]
    triage_wrong: float
    drafts_right: float
    warranty: Outcomes


@dataclass(frozen=True)
class Month:
    """One month in pounds, once the system is running."""

    people_saved: float
    errors_saved: float
    model: float
    upkeep: float
    model_changes: float
    platform: float

    @property
    def benefit(self) -> float:
        return self.people_saved + self.errors_saved

    @property
    def running(self) -> float:
        return self.model + self.upkeep + self.model_changes + self.platform

    @property
    def net(self) -> float:
        return self.benefit - self.running


def _change_per_task(system: str, v: Mapping[str, float], m: Measured) -> tuple[float, float]:
    """Minutes saved, and wrong outcomes avoided, for each task the system handles."""
    if system == "triage":
        minutes, wrong = v["triage.minutes_with_ai"], m.triage_wrong
    elif system == "drafts":
        bad = 1 - m.drafts_right
        minutes = (
            m.drafts_right * v["drafts.minutes_right_draft"] + bad * v["drafts.minutes_wrong_draft"]
        )
        wrong = bad * v["drafts.wrong_draft_sent"]
    else:
        minutes = people_minutes(m.warranty, v)
        wrong = m.warranty.acted_wrongly / m.warranty.cases
    return v[f"{system}.minutes_by_hand"] - minutes, v[f"{system}.wrong_by_hand"] - wrong


def month(system: str, v: Mapping[str, float], m: Measured) -> Month:
    handled = v[f"{system}.volume"] * v[f"{system}.adoption"]
    minutes, wrong = _change_per_task(system, v, m)
    day = v["shared.day_rate"]
    changes = v[f"{system}.model_changes_a_year"] * v[f"{system}.days_per_model_change"]
    return Month(
        people_saved=handled
        * minutes
        * v["shared.staff_cost_per_minute"]
        * v["shared.share_of_time_realised"],
        errors_saved=handled * wrong * v[f"{system}.cost_of_wrong"],
        model=handled * m.model_usd[system] * v["shared.gbp_per_usd"],
        upkeep=v[f"{system}.upkeep_days_a_month"] * day,
        model_changes=changes / MONTHS * day,
        platform=v[f"{system}.platform_a_month"],
    )


def build_cost(system: str, v: Mapping[str, float]) -> float:
    return v[f"{system}.build_days"] * v["shared.day_rate"]


def payback_months(build: float, net: float) -> float | None:
    """Months until the build cost is recovered, or None if it never is."""
    return build / net if net > 0 else None


def net_present_value(build: float, net: float, annual_rate: float, years: int) -> float:
    monthly = (1 + annual_rate) ** (1 / MONTHS) - 1
    return -build + sum(net / (1 + monthly) ** n for n in range(1, years * MONTHS + 1))


def ownership(system: str, a: Assumptions, m: Measured) -> dict[str, float]:
    """What the system costs to own for the whole period, line by line, undiscounted."""
    v = a.values()
    one = month(system, v, m)
    n = a.years * MONTHS
    lines = {
        "build": build_cost(system, v),
        "upkeep": one.upkeep * n,
        "model_changes": one.model_changes * n,
        "platform": one.platform * n,
        "model_calls": one.model * n,
    }
    return {**lines, "total": sum(lines.values())}


def _value(system: str, a: Assumptions, m: Measured, overrides: Mapping[str, float]) -> float:
    v = a.values(overrides)
    return net_present_value(
        build_cost(system, v), month(system, v, m).net, v["shared.discount_rate"], a.years
    )


def sensitivity(system: str, a: Assumptions, m: Measured) -> list[dict[str, Any]]:
    """Net present value with one input at its low, then its high, largest swing first."""
    inputs = a.inputs_for(system)
    if system == "warranty":
        inputs |= {k: r for k, r in a.inputs.items() if k.startswith("minutes.")}
    rows = []
    for key, r in inputs.items():
        low = _value(system, a, m, {key: r.low})
        high = _value(system, a, m, {key: r.high})
        rows.append(
            {
                "input": key,
                "low": r.low,
                "high": r.high,
                "value_at_low": round(low),
                "value_at_high": round(high),
                "swing": round(abs(high - low)),
            }
        )
    return sorted(rows, key=lambda row: -row["swing"])


def decide(system: str, a: Assumptions, m: Measured) -> dict[str, Any]:
    """The whole case for one system, and the funding rule's answer."""
    v = a.values()
    one, build = month(system, v, m), build_cost(system, v)
    payback = payback_months(build, one.net)
    value = net_present_value(build, one.net, v["shared.discount_rate"], a.years)
    checks = sensitivity(system, a, m)
    ends = [end for row in checks for end in (row["value_at_low"], row["value_at_high"])]
    positive = sum(end > 0 for end in ends) / len(ends)
    rule = a.funding_rule
    tests = {
        "payback": payback is not None and payback <= rule.max_payback_months,
        "net_present_value": value > rule.min_net_present_value,
        "checks_positive": positive >= rule.min_share_of_checks_positive,
    }
    return {
        "system": system,
        "name": a.names[system],
        "month": {
            "people_saved": round(one.people_saved),
            "errors_saved": round(one.errors_saved),
            "model_calls": round(one.model, 2),
            "upkeep": round(one.upkeep),
            "model_changes": round(one.model_changes),
            "platform": round(one.platform),
            "net": round(one.net),
        },
        "build": round(build),
        "payback_months": None if payback is None else round(payback, 1),
        "net_present_value": round(value),
        "share_of_checks_positive": round(positive, 3),
        "tests": tests,
        "fund": all(tests.values()),
        "sensitivity": checks,
    }
