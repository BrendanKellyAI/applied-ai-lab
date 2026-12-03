"""S5 E12's slide charts, from results/analysis.json. No API calls.

    uv run python episodes/s5-e12-self-checking-loops/charts.py

Three charts, each written to results/charts/ as a slide (PNG and SVG) and an article image:
logs diagnosed correctly by finding, cases resolved with Wilson intervals, and cost per case.
"""

import json
from pathlib import Path

from lab.agent.arm_charts import count_chart, resolved_chart
from lab.rag.fieldnote import ratio_bars

HERE = Path(__file__).parent
OUT = HERE / "results" / "charts"
PREFIX = "s5-e12-self-checking-loops"
LABELS = {
    "one-attempt": "No feedback",
    "raw": "Bare error",
    "structured": "Structured",
    "structured-stop": "Plus stops",
}


def _correct(cell: str) -> int:
    return int(cell.split(" of ")[0])


def diagnosis(analysis: dict) -> list[Path]:
    arms = analysis["arms"]
    by = {a: arms[a]["diagnosis"]["by_finding"] for a in LABELS}
    return count_chart(
        OUT,
        f"{PREFIX}-diagnosis",
        categories=list(LABELS.values()),
        series=[
            ("Genuine defects (24)", [_correct(by[a]["defect"]) for a in LABELS]),
            ("Exclusions (21)", [_correct(by[a]["exclusion"]) for a in LABELS]),
        ],
        units="Logs diagnosed correctly",
        sample_size="45 telemetry test cases each",
        footnote="A finish test in code refused closes that did not follow the counts",
    )


def cost(analysis: dict) -> list[Path]:
    arms = analysis["arms"]
    rows = [(LABELS[a], round(arms[a]["cost_to_one_attempt"]["per_case"], 2)) for a in LABELS]
    return ratio_bars(
        OUT,
        f"{PREFIX}-cost",
        rows=rows,
        units="Cost per case, multiple of no feedback",
        sample_size="45 test cases each",
        highlight_index=0,
        footnote="As billed, with cached input at its lower rate",
    )


def main() -> None:
    analysis = json.loads((HERE / "results" / "analysis.json").read_text(encoding="utf-8"))
    with_reference = {**analysis, "reference": "one-attempt"}
    paths = [
        *resolved_chart(with_reference, LABELS, OUT, f"{PREFIX}-resolved"),
        *diagnosis(analysis),
        *cost(analysis),
    ]
    for path in paths:
        print(path)


if __name__ == "__main__":
    main()
