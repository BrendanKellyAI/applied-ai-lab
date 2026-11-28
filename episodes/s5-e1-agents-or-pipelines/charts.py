"""S5 E1's slide charts, from results/analysis.json. No API calls.

    uv run python episodes/s5-e1-agents-or-pipelines/charts.py

Four charts, each written to results/charts/ as a slide (PNG and SVG) and an article image:
resolved by case kind, resolved overall, how each arm failed, and cost per case.
"""

import json
from pathlib import Path

from matplotlib.axes import Axes
from matplotlib.figure import Figure
from matplotlib.ticker import StrMethodFormatter

from lab.charts import ChartSpec, ChartStyle, export_chart, grouped_bars
from lab.rag.fieldnote import interval_bars, ratio_bars

HERE = Path(__file__).parent
OUT = HERE / "results" / "charts"
PREFIX = "s5-e1-agents-or-pipelines"
LABELS = {"pipeline": "Fixed pipeline", "agent": "Agent"}
KINDS = {
    "routine": "Routine",
    "above_limit": "Refund over the limit",
    "policy_detail": "Policy detail",
    "branching": "Branching",
    "missing_information": "Missing information",
    "adversarial": "Adversarial",
    "photo": "Photo",
}


def share(cell: dict) -> float:
    return cell["resolved"] / cell["of"]


def by_kind(analysis: dict) -> list[Path]:
    arms = analysis["arms"]
    sizes = ", ".join(f"{arms['agent']['by_kind'][k]['of']}" for k in KINDS)

    def draw(fig: Figure, ax: Axes, style: ChartStyle) -> None:
        grouped_bars(
            ax,
            categories=list(KINDS.values()),
            series=[
                (LABELS[name], [share(arms[name]["by_kind"][k]) for k in KINDS]) for name in LABELS
            ],
            style=style,
            horizontal=True,
        )

    spec = ChartSpec(
        name=f"{PREFIX}-by-kind",
        units="Cases resolved, share",
        sample_size=f"236 test cases; per kind {sizes}",
    )
    return export_chart(draw, OUT, spec)


def overall(analysis: dict) -> list[Path]:
    rows = []
    for name in ("agent", "pipeline"):
        cell = analysis["arms"][name]["resolved"]
        rows.append((LABELS[name], {"rate": share(cell), "low": cell["low"], "high": cell["high"]}))
    return interval_bars(
        OUT,
        f"{PREFIX}-resolved",
        rows=rows,
        units="Cases resolved, share (95% Wilson)",
        sample_size="236 test cases each",
        highlight_index=0,
    )


def failures(analysis: dict) -> list[Path]:
    arms = analysis["arms"]

    def draw(fig: Figure, ax: Axes, style: ChartStyle) -> None:
        grouped_bars(
            ax,
            categories=["Handed to a person", "Acted wrongly"],
            series=[
                (
                    LABELS[name],
                    [
                        arms[name]["unresolved"]["escalated_instead"],
                        arms[name]["unresolved"]["acted_wrongly"],
                    ],
                )
                for name in LABELS
            ],
            style=style,
            value_formatter=StrMethodFormatter("{x:g}"),
        )

    spec = ChartSpec(
        name=f"{PREFIX}-failures",
        units="Cases not resolved, by how",
        sample_size="236 test cases each",
        footnote="Acted wrongly: a wrong decision, record or unsafe action",
    )
    return export_chart(draw, OUT, spec)


def cost(analysis: dict) -> list[Path]:
    ratios = {name: analysis["arms"][name]["cost_ratios"] for name in LABELS}
    pipe = ratios["pipeline"]["per_case_to_agent"]
    pipe_flat = ratios["pipeline"]["per_case_to_agent_if_nothing_cached"]
    return ratio_bars(
        OUT,
        f"{PREFIX}-cost",
        rows=[
            ("Fixed pipeline", 1.0),
            ("Agent, as billed", round(1 / pipe, 1)),
            ("Agent, if nothing cached", round(1 / pipe_flat, 1)),
        ],
        units="Model cost per case, multiple of the pipeline",
        sample_size="236 test cases each",
        highlight_index=1,
        footnote="Cached input: repeated history billed at a lower rate",
    )


def main() -> None:
    analysis = json.loads((HERE / "results" / "analysis.json").read_text(encoding="utf-8"))
    for make in (by_kind, overall, failures, cost):
        for path in make(analysis):
            print(path)


if __name__ == "__main__":
    main()
