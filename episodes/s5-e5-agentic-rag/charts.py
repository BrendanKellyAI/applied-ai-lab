"""S5 E5's slide charts, from results/analysis.json. No API calls.

    uv run python episodes/s5-e5-agentic-rag/charts.py

Four charts, each written to results/charts/ as a slide (PNG and SVG) and an article image:
right overall, right by question type (pipeline against agent), searches per question, and
model cost per question.
"""

import json
from pathlib import Path

from matplotlib.axes import Axes
from matplotlib.figure import Figure

from lab.agent.arm_charts import count_chart
from lab.charts import ChartSpec, ChartStyle, export_chart, grouped_bars
from lab.rag.fieldnote import interval_bars, ratio_bars

HERE = Path(__file__).parent
OUT = HERE / "results" / "charts"
PREFIX = "s5-e5-agentic-rag"
LABELS = {
    "pipeline": "One search (S2 reference)",
    "agent": "Agent, up to 8 searches",
    "agent-capped": "Agent, up to 2 searches",
}
TYPES = {
    "two_part": "Two facts",
    "bridge": "Postcode, then region",
    "single": "One fact",
    "not_found": "Not in the library",
}
# The by-type chart's two arms (the house style allows two series), with short legend labels.
PAIR = {"pipeline": "One search", "agent": "Agent"}


def right(analysis: dict) -> list[Path]:
    arms = analysis["arms"]
    rows = [(LABELS[a], arms[a]["right"]) for a in LABELS]
    return interval_bars(
        OUT,
        f"{PREFIX}-right",
        rows=rows,
        units="Questions right, share (95% Wilson)",
        sample_size=f"{analysis['questions']} test questions each",
        highlight_index=0,
    )


def by_type(analysis: dict) -> list[Path]:
    arms = analysis["arms"]
    sizes = ", ".join(str(arms["pipeline"]["by_type"][t]["of"]) for t in TYPES)

    def draw(fig: Figure, ax: Axes, style: ChartStyle) -> None:
        grouped_bars(
            ax,
            categories=list(TYPES.values()),
            series=[
                (label, [arms[a]["by_type"][t]["rate"] for t in TYPES])
                for a, label in PAIR.items()
            ],
            style=style,
            horizontal=True,
        )

    spec = ChartSpec(
        name=f"{PREFIX}-by-type",
        units="Questions right, share",
        sample_size=f"{analysis['questions']} test questions; per type {sizes}",
        footnote="Not in the library: right means the answer said so",
    )
    return export_chart(draw, OUT, spec)


def searches(analysis: dict) -> list[Path]:
    spread = analysis["arms"]["agent"]["searches"]["distribution"]
    groups = {"1": ["1"], "2": ["2"], "3 to 4": ["3", "4"], "5 to 8": ["5", "6", "7", "8"]}
    counts = [sum(spread.get(n, 0) for n in members) for members in groups.values()]
    return count_chart(
        OUT,
        f"{PREFIX}-searches",
        categories=list(groups),
        series=[("Questions", counts)],
        units="Questions, by searches made",
        sample_size=f"{analysis['questions']} test questions",
        footnote="The agent, allowed up to 8 searches",
    )


def cost(analysis: dict) -> list[Path]:
    arms = analysis["arms"]
    rows = [(LABELS[a], round(arms[a]["cost_to_pipeline"]["per_question"], 2)) for a in LABELS]
    return ratio_bars(
        OUT,
        f"{PREFIX}-cost",
        rows=rows,
        units="Model cost per question, multiple of one search",
        sample_size=f"{analysis['questions']} test questions each",
        highlight_index=0,
        footnote="Answers and rerank calls, every input token at the full rate; judge excluded",
    )


def main() -> None:
    analysis = json.loads((HERE / "results" / "analysis.json").read_text(encoding="utf-8"))
    for path in (*right(analysis), *by_type(analysis), *searches(analysis), *cost(analysis)):
        print(path)


if __name__ == "__main__":
    main()
