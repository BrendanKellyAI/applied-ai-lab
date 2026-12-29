"""The cost of one completed task: the model, people's time, and the cost of getting it wrong."""

from collections.abc import Mapping
from dataclasses import asdict, dataclass


@dataclass(frozen=True)
class Outcomes:
    """What an arm did with its test cases."""

    cases: int
    resolved: int
    # Handed to a person although the arm could have settled them, and handed over rightly.
    handed_over: int
    handed_over_rightly: int
    # A count when measured; a fraction when testing the ends of its interval.
    acted_wrongly: float
    approvals: int


@dataclass(frozen=True)
class UnitCost:
    """Pounds a case."""

    model: float
    people: float
    errors: float
    resolved_share: float

    @property
    def total(self) -> float:
        return self.model + self.people + self.errors

    @property
    def per_resolved(self) -> float:
        return self.total / self.resolved_share

    def as_dict(self) -> dict[str, float]:
        parts = {**asdict(self), "total": self.total, "per_resolved": self.per_resolved}
        return {k: round(v, 5) for k, v in parts.items()}


def people_minutes(o: Outcomes, values: Mapping[str, float]) -> float:
    """Staff minutes a case: approvals, and every case a person had to take over."""
    taken_over = o.handed_over + o.handed_over_rightly
    return (
        o.approvals * values["minutes.approval"] + taken_over * values["minutes.escalation"]
    ) / o.cases


def agent_unit_cost(
    o: Outcomes, model_usd_per_case: float, values: Mapping[str, float]
) -> UnitCost:
    return UnitCost(
        model=model_usd_per_case * values["shared.gbp_per_usd"],
        people=people_minutes(o, values) * values["shared.staff_cost_per_minute"],
        errors=o.acted_wrongly / o.cases * values["warranty.cost_of_wrong"],
        resolved_share=o.resolved / o.cases,
    )


def by_hand_unit_cost(values: Mapping[str, float]) -> UnitCost:
    wrong = values["warranty.wrong_by_hand"]
    return UnitCost(
        model=0.0,
        people=values["warranty.minutes_by_hand"] * values["shared.staff_cost_per_minute"],
        errors=wrong * values["warranty.cost_of_wrong"],
        resolved_share=1 - wrong,
    )


def break_even_cost_of_wrong(
    a: Outcomes, a_usd: float, b: Outcomes, b_usd: float, values: Mapping[str, float]
) -> float | None:
    """The cost of a wrong action at which two arms cost the same a case.

    None when the two arms act wrongly equally often, or when one is cheaper at any cost.
    """
    free = {**values, "warranty.cost_of_wrong": 0.0}
    gap = agent_unit_cost(a, a_usd, free).total - agent_unit_cost(b, b_usd, free).total
    errors = b.acted_wrongly / b.cases - a.acted_wrongly / a.cases
    if errors == 0 or gap / errors <= 0:
        return None
    return gap / errors
