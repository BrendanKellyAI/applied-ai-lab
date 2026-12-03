"""S5 E13's slide charts, from results/analysis.json. No API calls.

    uv run python episodes/s5-e13-multi-agent-systems/charts.py

Three charts, each written to results/charts/ as a slide (PNG and SVG) and an article image:
cases resolved with Wilson intervals, input tokens per case against one agent, and what was
lost at a handoff.
"""

import json
from pathlib import Path

from lab.agent.arm_charts import count_chart, resolved_chart
from lab.rag.fieldnote import ratio_bars

HERE = Path(__file__).parent
OUT = HERE / "results" / "charts"
PREFIX = "s5-e13-multi-agent-systems"
LABELS = {"single": "One agent", "shared": "Team, shared", "brief": "Team, brief"}


def tokens(analysis: dict) -> list[Path]:
    arms = analysis["arms"]
    base = arms["single"]["per_case"]["input_tokens"]
    rows = [(LABELS[a], round(arms[a]["per_case"]["input_tokens"] / base, 2)) for a in LABELS]
    return ratio_bars(
        OUT,
        f"{PREFIX}-tokens",
        rows=rows,
        units="Input tokens per case, multiple of one agent",
        sample_size="236 test cases each",
        highlight_index=0,
    )


def lost(analysis: dict) -> list[Path]:
    arms = analysis["arms"]
    return count_chart(
        OUT,
        f"{PREFIX}-lost",
        categories=list(LABELS.values()),
        series=[
            ("Questions to the customer", [arms[a]["questions"]["questions_per_case"] * 100 for a in LABELS]),
            ("Answered: it is in my message", [arms[a]["questions"]["pointed_back"] for a in LABELS]),
        ],
        units="Per 100 cases, and in all",
        sample_size="236 test cases each",
        footnote="A customer pointing back to their message: the agent asked for something already said",
    )


def main() -> None:
    analysis = json.loads((HERE / "results" / "analysis.json").read_text(encoding="utf-8"))
    with_reference = {**analysis, "reference": "single"}
    paths = [
        *resolved_chart(with_reference, LABELS, OUT, f"{PREFIX}-resolved"),
        *tokens(analysis),
        *lost(analysis),
    ]
    for path in paths:
        print(path)


if __name__ == "__main__":
    main()
