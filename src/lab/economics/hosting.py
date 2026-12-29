"""An API paid by the token against a GPU paid by the hour."""

from dataclasses import dataclass

HOURS_A_MONTH = 730


@dataclass(frozen=True)
class Host:
    """A machine that answers messages. Speed is measured; the hourly price is a list price."""

    usd_per_hour: float
    seconds_per_1000: float

    @property
    def always_on(self) -> float:
        return self.usd_per_hour * HOURS_A_MONTH

    @property
    def capacity(self) -> float:
        """Messages a month if it never stopped."""
        return HOURS_A_MONTH * 3600 / self.seconds_per_1000 * 1000

    def by_the_hour(self, messages: float) -> float:
        """Rented only while it works, for example one batch a night."""
        return messages / 1000 * self.seconds_per_1000 / 3600 * self.usd_per_hour


def break_even_messages(host: Host, api_usd_per_message: float) -> float | None:
    """Messages a month at which an always-on machine costs what the API does.

    None when one machine could not answer that many.
    """
    if api_usd_per_message <= 0:
        raise ValueError("an API price must be above zero")
    volume = host.always_on / api_usd_per_message
    return volume if volume <= host.capacity else None
