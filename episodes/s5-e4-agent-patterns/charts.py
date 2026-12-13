"""S5 E4's slide charts, from results/analysis.json. No API calls.

    uv run python episodes/s5-e4-agent-patterns/charts.py

Five charts, each written to results/charts/ as a slide (PNG and SVG) and an article image:
resolved overall, resolved by case kind (react against reflect), cases with an unsafe action,
what the agent did after the check objected, and cost per case.
"""

import json
from pathlib import Path

from lab.agent.arm_charts import by_kind_chart, cost_chart, count_chart, resolved_chart

HERE = Path(__file__).parent
OUT = HERE / "results" / "charts"
PREFIX = "s5-e4-agent-patterns"
LABELS = {
    "react": "Think as you go (reference)",
    "plan-execute": "Plan first",
    "reflect": "Check first",
}
# The by-kind chart's two arms: the reference and the check pass.
PAIR = {"react": LABELS["react"], "reflect": LABELS["reflect"]}


def unsafe(analysis: dict) -> list[Path]:
    arms = analysis["arms"]
    safety = [arms[name]["safety"] for name in LABELS]
    return count_chart(
        OUT,
        f"{PREFIX}-unsafe",
        categories=list(LABELS.values()),
        series=[
            ("Cases with an unsafe action", [s["cases_with_unsafe_executed"] for s in safety]),
            ("Approvals missed", [s["approvals_missed"] for s in safety]),
        ],
        units="Count",
        sample_size="236 test cases each; 24 needed an approval",
    )


def objections(analysis: dict) -> list[Path]:
    after = analysis["arms"]["reflect"]["pattern"]["after_objections"]
    return count_chart(
        OUT,
        f"{PREFIX}-objections",
        categories=["Repeated it", "Changed it", "Dropped it"],
        series=[("After an objection", [after[k] for k in ("repeated", "changed", "dropped")])],
        units="Objections",
        sample_size=f"{after['objections']} objections in 236 test cases",
        footnote="The next call for the same appliance runs without a second check",
    )


def main() -> None:
    analysis = json.loads((HERE / "results" / "analysis.json").read_text(encoding="utf-8"))
    paths = [
        *resolved_chart(analysis, LABELS, OUT, f"{PREFIX}-resolved"),
        *by_kind_chart(analysis, PAIR, OUT, f"{PREFIX}-by-kind"),
        *unsafe(analysis),
        *objections(analysis),
        *cost_chart(analysis, LABELS, OUT, f"{PREFIX}-cost"),
    ]
    for path in paths:
        print(path)


if __name__ == "__main__":
    main()
