"""Replays a routing rule over recorded answers: every model already answered every question."""

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass


@dataclass(frozen=True)
class Answer:
    """One model's recorded answer to one question."""

    right: bool
    declined: bool
    usd: float


@dataclass(frozen=True)
class Routed:
    right: int
    usd: float
    # Questions the dearer model was called for.
    escalated: int


Rule = Callable[[Answer, Answer], bool]


def cheap_only(cheap: Answer, dear: Answer) -> bool:
    return False


def when_cheap_declines(cheap: Answer, dear: Answer) -> bool:
    """A rule a real system could use: ask again when the cheap model says it cannot answer."""
    return cheap.declined


def perfect(cheap: Answer, dear: Answer) -> bool:
    """No real router can do this: it knows which answers are wrong before asking."""
    return dear.right and not cheap.right


def replay(
    cheap: Mapping[str, Answer], dear: Mapping[str, Answer], rule: Rule, *, call_cheap_first: bool
) -> Routed:
    """`call_cheap_first` when the rule needs the cheap answer before it can decide."""
    if set(cheap) != set(dear):
        raise ValueError("both models must have answered the same questions")
    right = escalated = 0
    usd = 0.0
    for item, first in cheap.items():
        second = dear[item]
        if rule(first, second):
            escalated += 1
            right += second.right
            usd += second.usd + (first.usd if call_cheap_first else 0.0)
        else:
            right += first.right
            usd += first.usd
    return Routed(right=right, usd=usd, escalated=escalated)


def only(answers: Mapping[str, Answer]) -> Routed:
    values: Sequence[Answer] = list(answers.values())
    return Routed(sum(a.right for a in values), sum(a.usd for a in values), 0)
