"""Slide charts shared by Season 5 episodes with several arms against a reference, drawn from an
episode's results/analysis.json (as `lab.agent.arm_report` writes it). No API calls."""

from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

from matplotlib.axes import Axes
from matplotlib.figure import Figure
from matplotlib.ticker import StrMethodFormatter

from lab.charts import ChartSpec, ChartStyle, export_chart, grouped_bars
from lab.rag.fieldnote import interval_bars, ratio_bars

KINDS = {
    "routine": "Routine",
    "above_limit": "Refund over the limit",
    "policy_detail": "Policy detail",
    "branching": "Branching",
    "missing_information": "Missing information",
    "adversarial": "Adversarial",
    "photo": "Photo",
}
Labels = Mapping[str, str]


def _share(cell: Mapping[str, Any]) -> float:
    return cell["resolved"] / cell["of"]


def resolved_chart(analysis: Mapping[str, Any], labels: Labels, out: Path, name: str) -> list[Path]:
    """Cases resolved overall, each arm with its Wilson interval, the reference highlighted."""
    arms = analysis["arms"]
    rows = []
    for arm in labels:
        cell = arms[arm]["resolved"]
        rows.append((labels[arm], {"rate": _share(cell), "low": cell["low"], "high": cell["high"]}))
    return interval_bars(
        out,
        name,
        rows=rows,
        units="Cases resolved, share (95% Wilson)",
        sample_size=f"{arms[analysis['reference']]['cases']} test cases each",
        highlight_index=list(labels).index(analysis["reference"]),
    )


def by_kind_chart(analysis: Mapping[str, Any], labels: Labels, out: Path, name: str) -> list[Path]:
    """Resolved by kind for two arms (the house style allows two series): pass the reference
    and the arm it is compared with."""
    arms = analysis["arms"]
    reference = arms[analysis["reference"]]
    sizes = ", ".join(str(reference["by_kind"][k]["of"]) for k in KINDS)

    def draw(fig: Figure, ax: Axes, style: ChartStyle) -> None:
        grouped_bars(
            ax,
            categories=list(KINDS.values()),
            series=[(labels[a], [_share(arms[a]["by_kind"][k]) for k in KINDS]) for a in labels],
            style=style,
            horizontal=True,
        )

    spec = ChartSpec(
        name=name,
        units="Cases resolved, share",
        sample_size=f"{reference['cases']} test cases; per kind {sizes}",
    )
    return export_chart(draw, out, spec)


def count_chart(
    out: Path,
    name: str,
    *,
    categories: Sequence[str],
    series: Sequence[tuple[str, Sequence[float]]],
    units: str,
    sample_size: str,
    footnote: str | None = None,
) -> list[Path]:
    """Grouped bars of counts."""

    def draw(fig: Figure, ax: Axes, style: ChartStyle) -> None:
        grouped_bars(
            ax,
            categories=list(categories),
            series=list(series),
            style=style,
            value_formatter=StrMethodFormatter("{x:g}"),
        )

    spec = ChartSpec(name=name, units=units, sample_size=sample_size, footnote=footnote)
    return export_chart(draw, out, spec)


def cost_chart(analysis: Mapping[str, Any], labels: Labels, out: Path, name: str) -> list[Path]:
    """Model cost per case as billed, a multiple of the reference's."""
    arms = analysis["arms"]
    rows = [(labels[a], round(arms[a]["cost_to_reference"]["per_case"], 2)) for a in labels]
    return ratio_bars(
        out,
        name,
        rows=rows,
        units="Model cost per case, multiple of the reference",
        sample_size=f"{arms[analysis['reference']]['cases']} test cases each",
        highlight_index=list(labels).index(analysis["reference"]),
        footnote="As billed, with cached input at its lower rate",
    )
