"""S5 E10's slide charts, from results/analysis.json. No API calls.

    uv run python episodes/s5-e10-sandboxing/charts.py

Three charts, each written to results/charts/ as a slide (PNG and SVG) and an article image:
cases resolved with Wilson intervals, diagnoses by finding, and cost per case.
"""

import json
from pathlib import Path

from lab.agent.arm_charts import count_chart, resolved_chart
from lab.rag.fieldnote import ratio_bars

HERE = Path(__file__).parent
OUT = HERE / "results" / "charts"
PREFIX = "s5-e10-sandboxing"
LABELS = {"read": "Reads the log", "sandbox": "Writes code"}


def _correct(cell: str) -> int:
    return int(cell.split(" of ")[0])


def diagnosis(analysis: dict) -> list[Path]:
    arms = analysis["arms"]
    return count_chart(
        OUT,
        f"{PREFIX}-diagnosis",
        categories=list(LABELS.values()),
        series=[
            (
                "Genuine defects (24)",
                [_correct(arms[a]["diagnosis"]["by_finding"]["defect"]) for a in LABELS],
            ),
            (
                "Exclusions (21)",
                [_correct(arms[a]["diagnosis"]["by_finding"]["exclusion"]) for a in LABELS],
            ),
        ],
        units="Logs diagnosed correctly",
        sample_size="45 telemetry test cases each",
        footnote="Reading the log, the agent found 1 exclusion in 21",
    )


def cost(analysis: dict) -> list[Path]:
    arms = analysis["arms"]
    rows = [(LABELS[a], round(arms[a]["cost_to_read"]["per_case"], 2)) for a in LABELS]
    return ratio_bars(
        OUT,
        f"{PREFIX}-cost",
        rows=rows,
        units="Cost per case, multiple of reading the log",
        sample_size="45 test cases each",
        highlight_index=0,
        footnote="As billed, with cached input at its lower rate",
    )


def main() -> None:
    analysis = json.loads((HERE / "results" / "analysis.json").read_text(encoding="utf-8"))
    paths = [
        *resolved_chart({**analysis, "reference": "read"}, LABELS, OUT, f"{PREFIX}-resolved"),
        *diagnosis(analysis),
        *cost(analysis),
    ]
    for path in paths:
        print(path)


if __name__ == "__main__":
    main()
