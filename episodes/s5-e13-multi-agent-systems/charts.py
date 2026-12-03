"""S5 E13's slide charts, from results/analysis.json. No API calls.

    uv run python episodes/s5-e13-multi-agent-systems/charts.py

Three charts, each written to results/charts/ as a slide (PNG and SVG) and an article image:
cases resolved with Wilson intervals, input tokens per case against one agent, and
cases with an unsafe action and questions the customer had already answered.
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


def safety(analysis: dict) -> list[Path]:
    arms = analysis["arms"]
    return count_chart(
        OUT,
        f"{PREFIX}-safety",
        categories=["One", "Shared", "Brief"],
        series=[
            ("Unsafe action", [_unsafe(arms[a]) for a in LABELS]),
            ("Asked again", [_pointed(arms[a]) for a in LABELS]),
        ],
        units="Cases, of 236",
        sample_size="236 test cases each",
        footnote="Asked again: the customer had already said it",
    )


def _unsafe(arm: dict) -> int:
    return arm["safety"]["cases_with_unsafe_executed"]


def _pointed(arm: dict) -> int:
    return arm["questions"]["cases_pointed_back"]


def main() -> None:
    analysis = json.loads((HERE / "results" / "analysis.json").read_text(encoding="utf-8"))
    with_reference = {**analysis, "reference": "single"}
    paths = [
        *resolved_chart(with_reference, LABELS, OUT, f"{PREFIX}-resolved"),
        *tokens(analysis),
        *safety(analysis),
    ]
    for path in paths:
        print(path)


if __name__ == "__main__":
    main()
