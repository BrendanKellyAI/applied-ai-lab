"""S5 E6's slide charts, from results/analysis.json. No API calls.

    uv run python episodes/s5-e6-multimodal-agents/charts.py

Four charts, each written to results/charts/ as a slide (PNG and SVG) and an article image:
resolved overall, fields read right by photo quality (high against low detail), fields wrong or
guessed per arm, and cost per case.
"""

import json
from pathlib import Path

from matplotlib.axes import Axes
from matplotlib.figure import Figure

from lab.agent.arm_charts import count_chart, resolved_chart
from lab.charts import ChartSpec, ChartStyle, export_chart, grouped_bars
from lab.rag.fieldnote import ratio_bars

HERE = Path(__file__).parent
OUT = HERE / "results" / "charts"
PREFIX = "s5-e6-multimodal-agents"
LABELS = {
    "read": "Read the photo (reference)",
    "read-low": "Read at low detail",
    "ask": "Ask the customer",
    "confirm": "Read, ask when unsure",
}
QUALITIES = {"sharp": "Sharp", "blurred": "Blurred", "angled": "Angled", "glare": "Glare"}
DETAIL = {"read": "High detail", "read-low": "Low detail"}
SHORT = {"read": "Read", "read-low": "Low detail", "ask": "Ask", "confirm": "Read, ask if unsure"}


def fields_by_quality(analysis: dict) -> list[Path]:
    arms = analysis["arms"]

    def share(arm: str, quality: str) -> float:
        counts = arms[arm]["fields"]["by_quality"][quality]
        return counts.get("read_right", 0) / max(1, sum(counts.values()))

    def draw(fig: Figure, ax: Axes, style: ChartStyle) -> None:
        grouped_bars(
            ax,
            categories=list(QUALITIES.values()),
            series=[(DETAIL[a], [share(a, q) for q in QUALITIES]) for a in DETAIL],
            style=style,
        )

    sizes = ", ".join(str(sum(arms["read"]["fields"]["by_quality"][q].values())) for q in QUALITIES)
    spec = ChartSpec(
        name=f"{PREFIX}-fields",
        units="Fields read right from the photo, share",
        sample_size=f"Fields per quality: {sizes}",
    )
    return export_chart(draw, OUT, spec)


def mistakes(analysis: dict) -> list[Path]:
    arms = analysis["arms"]
    return count_chart(
        OUT,
        f"{PREFIX}-mistakes",
        categories=list(SHORT.values()),
        series=[
            (
                "Wrong, clear photo",
                [arms[a]["fields"]["readable"].get("read_wrong", 0) for a in LABELS],
            ),
            (
                "Guessed, unreadable",
                [arms[a]["fields"]["unreadable_guesses"] for a in LABELS],
            ),
        ],
        units="Fields",
        sample_size="Per arm: 100 fields readable, 20 not",
        footnote="Ask sees no photo: its wrong fields were made up",
    )


def cost(analysis: dict) -> list[Path]:
    arms = analysis["arms"]
    rows = [
        (LABELS[a], round(arms[a]["cost_to_reference"]["per_case_if_nothing_cached"], 2))
        for a in LABELS
    ]
    return ratio_bars(
        OUT,
        f"{PREFIX}-cost",
        rows=rows,
        units="Model cost per case, multiple of the reference",
        sample_size="60 test cases each",
        highlight_index=0,
        footnote="Every input token at the full rate",
    )


def main() -> None:
    analysis = json.loads((HERE / "results" / "analysis.json").read_text(encoding="utf-8"))
    paths = [
        *resolved_chart(analysis, LABELS, OUT, f"{PREFIX}-resolved"),
        *fields_by_quality(analysis),
        *mistakes(analysis),
        *cost(analysis),
    ]
    for path in paths:
        print(path)


if __name__ == "__main__":
    main()
