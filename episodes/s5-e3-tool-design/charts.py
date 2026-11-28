"""S5 E3's slide charts, from results/analysis.json. No API calls.

    uv run python episodes/s5-e3-tool-design/charts.py

Four charts, each written to results/charts/ as a slide (PNG and SVG) and an article image:
resolved overall, resolved by case kind (clear against raised), tool errors and recoveries,
and cost per case.
"""

import json
from pathlib import Path

from lab.agent.arm_charts import by_kind_chart, cost_chart, count_chart, resolved_chart

HERE = Path(__file__).parent
OUT = HERE / "results" / "charts"
PREFIX = "s5-e3-tool-design"
LABELS = {
    "clear": "Clear (reference)",
    "terse": "Terse",
    "strict": "Strict schemas",
    "raised": "Errors raised",
}
# The by-kind chart's two arms: the reference and the one C2 compares it with.
PAIR = {"clear": LABELS["clear"], "raised": LABELS["raised"]}


def errors(analysis: dict) -> list[Path]:
    arms = analysis["arms"]
    errors = [arms[name]["tool_errors"] for name in LABELS]
    return count_chart(
        OUT,
        f"{PREFIX}-errors",
        categories=list(LABELS.values()),
        series=[
            ("Tool errors", [e["errors"] for e in errors]),
            ("Recovered", [e["recovered"] for e in errors]),
        ],
        units="Count",
        sample_size="236 test cases each",
        footnote="Recovered: the same tool called again later and succeeding",
    )


def main() -> None:
    analysis = json.loads((HERE / "results" / "analysis.json").read_text(encoding="utf-8"))
    paths = [
        *resolved_chart(analysis, LABELS, OUT, f"{PREFIX}-resolved"),
        *by_kind_chart(analysis, PAIR, OUT, f"{PREFIX}-by-kind"),
        *errors(analysis),
        *cost_chart(analysis, LABELS, OUT, f"{PREFIX}-cost"),
    ]
    for path in paths:
        print(path)


if __name__ == "__main__":
    main()
