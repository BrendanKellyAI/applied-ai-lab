"""S5 E11's slide charts, from results/analysis.json. No API calls.

    uv run python episodes/s5-e11-human-in-the-loop/charts.py

Three charts, each written to results/charts/ as a slide (PNG and SVG) and an article image:
cases resolved with Wilson intervals, what each arm asked of a person, and human minutes.
"""

import json
from pathlib import Path

from lab.agent.arm_charts import count_chart, resolved_chart
from lab.rag.fieldnote import ratio_bars

HERE = Path(__file__).parent
OUT = HERE / "results" / "charts"
PREFIX = "s5-e11-human-in-the-loop"
LABELS = {"ask-by-policy": "By policy", "ask-every": "Every refund", "never-ask": "Never"}


def asked(analysis: dict) -> list[Path]:
    arms = analysis["arms"]
    return count_chart(
        OUT,
        f"{PREFIX}-asked",
        categories=list(LABELS.values()),
        series=[
            ("Approval requests", [arms[a]["approvals"]["requested"] for a in LABELS]),
            (
                "Escalations not due",
                [arms[a]["handed_over"]["escalations_not_due"] for a in LABELS],
            ),
        ],
        units="Times a person was needed",
        sample_size="236 test cases each",
        footnote="Escalations not due: the policy did not send that appliance to a person",
    )


def minutes(analysis: dict) -> list[Path]:
    arms = analysis["arms"]
    base = arms["ask-by-policy"]["human_minutes"]["total"]
    rows = [(LABELS[a], round(arms[a]["human_minutes"]["total"] / base, 2)) for a in LABELS]
    return ratio_bars(
        OUT,
        f"{PREFIX}-minutes",
        rows=rows,
        units="Human time, multiple of asking by policy",
        sample_size="236 test cases each",
        highlight_index=0,
        footnote="Invented: 2 minutes an approval, 10 an escalation",
    )


def main() -> None:
    analysis = json.loads((HERE / "results" / "analysis.json").read_text(encoding="utf-8"))
    with_reference = {**analysis, "reference": "ask-by-policy"}
    paths = [
        *resolved_chart(with_reference, LABELS, OUT, f"{PREFIX}-resolved"),
        *asked(analysis),
        *minutes(analysis),
    ]
    for path in paths:
        print(path)


if __name__ == "__main__":
    main()
