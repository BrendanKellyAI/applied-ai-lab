"""One slide chart for each Season 6 calculation, from its results file."""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from matplotlib.axes import Axes
from matplotlib.figure import Figure
from matplotlib.ticker import FuncFormatter

from lab.charts import WHITE, ChartSpec, ChartStyle, export_chart, grouped_bars


@dataclass(frozen=True)
class Bars:
    categories: Sequence[str]
    series: Sequence[tuple[str, Sequence[float]]]
    # (series, category) of the one finding, or None with `no_highlight_note` set.
    highlight: tuple[int, int] | None
    spec: ChartSpec
    value: str = "{:,.0f}"


def _draw(bars: Bars, out: Path) -> list[Path]:
    def draw(fig: Figure, ax: Axes, style: ChartStyle) -> None:
        grouped_bars(
            ax,
            categories=bars.categories,
            series=bars.series,
            style=style,
            highlight_bar=bars.highlight,
            value_formatter=FuncFormatter(lambda x, _: bars.value.format(x)),
            horizontal=True,
        )
        # Bars can fall on either side of zero, so zero needs a line of its own.
        ax.axvline(0, color=WHITE, linewidth=style.line_width_pt / 2)

    return export_chart(draw, out, bars.spec)


def token_pricing(r: Mapping[str, Any]) -> Bars:
    bill = r["bills"]["warranty/agent-rules"]
    tokens, cost = bill["share_of_tokens"], bill["share_of_cost"]
    return Bars(
        ["Fresh input", "Cached input", "Output"],
        [
            ("Share of tokens", [tokens["input"], tokens["cached_input"], tokens["output"]]),
            (
                "Share of cost",
                [
                    cost["input"] + cost["cache_write_premium"],
                    cost["cached_input"],
                    cost["reasoning"] + cost["answer"],
                ],
            ),
        ],
        (1, 2),
        ChartSpec(
            "s6-e1-token-pricing",
            "Share of the warranty agent's total",
            "236 warranty cases",
            footnote="List prices of 29 December 2026",
        ),
        "{:.0%}",
    )


def prompt_caching(r: Mapping[str, Any]) -> Bars:
    r = r["back_to_back"]
    arms = {
        "one-line": "One line\n308 tokens",
        "definitions": "Definitions\n947 tokens",
        "unsure": "Full rules\n1,193 tokens",
        "8-examples": "8 examples\n1,512 tokens",
        "32-examples": "32 examples\n4,654 tokens",
    }
    return Bars(
        list(arms.values()),
        [("Cost", [r[a]["cost_to_definitions"] for a in arms])],
        (0, 2),
        ChartSpec(
            "s6-e2-recorded",
            "Cost per message, multiple of the 947-token prompt",
            "600 messages each",
            footnote="Calls sent back to back",
        ),
        "{:.1f}",
    )


def cache_gaps(r: Mapping[str, Any]) -> Bars:
    gaps = r["after_a_gap"]["gaps"]
    return Bars(
        [f"{gap} min\n{g['read_from_cache']} of {g['pairs']}" for gap, g in gaps.items()],
        [("Read from the cache", [g["read_from_cache"] / g["pairs"] for g in gaps.values()])],
        None,
        ChartSpec(
            "s6-e2-gaps",
            "Repeated prompts read from the cache, by wait",
            "40 pairs a gap",
            no_highlight_note="OpenAI documents a life of at least 30 minutes",
            footnote="gpt-6-luna, 29 December 2026",
        ),
        "{:.0%}",
    )


ARMS = {
    "warranty/pipeline": "Pipeline",
    "warranty/agent": "Agent",
    "warranty/agent-rules": "Agent, rules in code",
}


def unit_economics(r: Mapping[str, Any]) -> Bars:
    names = {"by_hand": "By hand", **ARMS}
    return Bars(
        list(names.values()),
        [
            ("Per case", [r[a]["total"] for a in names]),
            ("Per resolved case", [r[a]["per_resolved"] for a in names]),
        ],
        (1, 3),
        ChartSpec(
            "s6-e3-unit-economics",
            "Cost in GBP",
            "236 test cases each; by hand is assumed",
            footnote="Staff time and cost of errors are invented",
        ),
    )


def cost_of_errors(r: Mapping[str, Any]) -> Bars:
    totals = r["total_by_cost_of_wrong"]
    costs = list(totals["warranty/pipeline"])
    shown = ("warranty/pipeline", "warranty/agent-rules")
    return Bars(
        [f"GBP {c}" for c in costs],
        [(ARMS[a], [totals[a][c] for c in costs]) for a in shown],
        None,
        ChartSpec(
            "s6-e4-cost-of-errors",
            "Cost per case in GBP, by cost of one wrong outcome",
            "236 test cases each",
            no_highlight_note="The cheaper system changes near GBP 49",
            footnote="Staff time and cost of errors are invented",
        ),
    )


def cost_forecasting(r: Mapping[str, Any]) -> Bars:
    names = {
        "dry_run": "No model calls",
        "earlier_run": "An earlier\nexperiment",
        "own_pilot": "Its own pilot",
    }
    spreads = r["actual_over_estimate"]
    return Bars(
        [f"{label}\n({spreads[k]['runs']} runs)" for k, label in names.items()],
        [
            ("Lowest", [spreads[k]["lowest"] for k in names]),
            ("Highest", [spreads[k]["highest"] for k in names]),
        ],
        (1, 2),
        ChartSpec(
            "s6-e5-cost-forecasting",
            "Tokens used, multiple of the estimate",
            f"{sum(s['runs'] for s in spreads.values())} Season 5 runs",
            footnote="1.00 means the estimate was right",
        ),
        "{:.2f}",
    )


SYSTEMS = {"triage": "Triage", "drafts": "Reply drafts", "warranty": "Warranty agent"}


def total_cost(r: Mapping[str, Any]) -> Bars:
    names = {
        "build": "Build",
        "upkeep": "Upkeep",
        "model_changes": "Model changes",
        "platform": "Platform",
        "model_calls": "Model calls",
    }
    lines = r["systems"]["warranty"]["lines"]
    return Bars(
        [f"{name}\nGBP {lines[k]:,}" for k, name in names.items()],
        [("Cost", [lines[k] for k in names])],
        None,
        ChartSpec(
            "s6-e6-total-cost-of-ownership",
            "Three-year cost in GBP, warranty agent",
            "2,560 claims a month",
            no_highlight_note="Model calls are too small to see at this scale",
            footnote="All but model calls are invented inputs",
        ),
    )


def model_routing(r: Mapping[str, Any]) -> Bars:
    route = r["routes"]["claude-sonnet-5-5"]
    rows = {
        "Cheap model only": r["cheap_only"]["right"],
        "Dear model only": route["dear_only"]["right"],
        "Ask again when\nit declines": route["when_cheap_declines"]["right"],
        "Perfect router": route["perfect"]["right"],
    }
    return Bars(
        [f"{name}: {right}" for name, right in rows.items()],
        [("Handled right", list(rows.values()))],
        (0, 3),
        ChartSpec(
            "s6-e7-model-routing",
            "Questions handled right, of 520",
            "520 questions, both models recorded",
            footnote="gpt-6-luna and claude-sonnet-5-5",
        ),
    )


def self_hosting(r: Mapping[str, Any]) -> Bars:
    rows = {
        "API": r["api_usd"]["definitions"],
        "GPU by the hour": r["rented_by_the_hour_usd"],
        "GPU always on": r["always_on_usd"],
    }
    return Bars(
        [f"{name}\nUSD {usd:,.2f}" for name, usd in rows.items()],
        [("Cost", list(rows.values()))],
        (0, 2),
        ChartSpec(
            "s6-e8-self-hosting",
            "USD a month at Halvard's volume",
            "20,250 messages a month",
            footnote="Compute only: no setup, start-up time or upkeep",
        ),
    )


def switching_costs(r: Mapping[str, Any]) -> Bars:
    names = {
        "gpt-5.6-luna": "Previous version",
        "claude-haiku-5-5": "Anthropic",
        "gemini-3.5-flash-lite": "Google",
    }
    return Bars(
        ["Today's model", *names.values()],
        [("Bill", [1.0, *(r["models"][m]["bill_to_today"] for m in names)])],
        None,
        ChartSpec(
            "s6-e9-switching-costs",
            "Model bill for the whole system, multiple of today's",
            "520 questions each",
            no_highlight_note="None of the three is cheaper than today's",
            footnote="Answers and search, list prices of 29 December 2026",
        ),
        "{:.1f}",
    )


def vendor_pricing(r: Mapping[str, Any]) -> Bars:
    systems = r["systems"]
    return Bars(
        list(SYSTEMS.values()),
        [
            ("Per task", [systems[s]["per_task"] for s in SYSTEMS]),
            ("Per finished task", [systems[s]["per_finished_task"] for s in SYSTEMS]),
        ],
        None,
        ChartSpec(
            "s6-e10-vendor-pricing",
            "GBP at which buying matches building",
            "three years",
            no_highlight_note="Fewer tasks a month raise every price",
            footnote="Staff costs and volumes are invented",
        ),
        "{:.2f}",
    )


INPUT_NAMES = {
    "warranty.wrong_by_hand": "Errors made by hand",
    "shared.share_of_time_realised": "Saved time put to use",
    "warranty.cost_of_wrong": "Cost of a wrong outcome",
    "warranty.minutes_by_hand": "Minutes by hand",
    "shared.staff_cost_per_minute": "Staff cost a minute",
    "warranty.upkeep_days_a_month": "Upkeep days",
}


def business_case(r: Mapping[str, Any]) -> Bars:
    rows = r["systems"]["warranty"]["sensitivity"][: len(INPUT_NAMES)]
    return Bars(
        [INPUT_NAMES.get(row["input"], row["input"]) for row in rows],
        [
            ("At its low", [row["value_at_low"] / 1000 for row in rows]),
            ("At its high", [row["value_at_high"] / 1000 for row in rows]),
        ],
        None,
        ChartSpec(
            "s6-e11-business-case",
            "Net present value, GBP thousand",
            "warranty agent, three years",
            no_highlight_note="One input changed at a time; below zero does not pay",
            footnote="Business inputs are invented",
        ),
    )


def recap(r: Mapping[str, Any]) -> Bars:
    """E12: the season's decision, with the simpler warranty system beside the agent."""
    systems, options = r["systems"], r["warranty_options"]
    rows = {
        "Triage": systems["triage"],
        "Reply drafts": systems["drafts"],
        "Warranty pipeline": options["warranty/pipeline"],
        "Warranty agent": options["warranty/agent-rules"],
    }
    return Bars(
        [
            f"{name}\n{'Passes the rule' if row['fund'] else 'Not yet'}"
            for name, row in rows.items()
        ],
        [("Net present value", [row["net_present_value"] / 1000 for row in rows.values()])],
        (0, 3),
        ChartSpec(
            "s6-e12-recap",
            "Net present value, GBP thousand",
            "three years",
            footnote="Business inputs are invented; rule fixed before results",
        ),
    )


CHARTS = {
    "s6-e1-token-pricing": token_pricing,
    "s6-e2-prompt-caching": prompt_caching,
    "s6-e3-unit-economics": unit_economics,
    "s6-e4-cost-of-errors": cost_of_errors,
    "s6-e5-cost-forecasting": cost_forecasting,
    "s6-e6-total-cost-of-ownership": total_cost,
    "s6-e7-model-routing": model_routing,
    "s6-e8-self-hosting": self_hosting,
    "s6-e9-switching-costs": switching_costs,
    "s6-e10-vendor-pricing": vendor_pricing,
    "s6-e11-business-case": business_case,
}


def draw_all(results: Mapping[str, Mapping[str, Any]], out: Path) -> list[Path]:
    paths: list[Path] = []
    for episode, data in results.items():
        paths += _draw(CHARTS[episode](data), out / episode / "results" / "charts")
    caching = results.get("s6-e2-prompt-caching")
    if caching and caching["after_a_gap"]:
        paths += _draw(cache_gaps(caching), out / "s6-e2-prompt-caching" / "results" / "charts")
    if case := results.get("s6-e11-business-case"):
        paths += _draw(recap(case), out / "s6-e11-business-case" / "results" / "charts")
    return paths
