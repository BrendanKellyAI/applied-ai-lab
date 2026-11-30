"""S5 E7's slide charts, from results/analysis.json. No API calls.

    uv run python episodes/s5-e7-agent-memory/charts.py

Four charts, each written to results/charts/ as a slide (PNG and SVG) and an article image:
resolved overall, resolved on the cases that depend on memory, input tokens by position in the
sequence (transcripts against notes), and cost per case.
"""

import json
from pathlib import Path

from lab.agent.arm_charts import count_chart, resolved_chart
from lab.rag.fieldnote import ratio_bars

HERE = Path(__file__).parent
OUT = HERE / "results" / "charts"
PREFIX = "s5-e7-agent-memory"
LABELS = {
    "none": "No memory (reference)",
    "transcripts": "Past transcripts",
    "episodic": "Notes, recalled",
    "semantic": "Notes and facts",
    "procedural": "Plus lessons",
}
SHORT = {
    "none": "None",
    "transcripts": "Transcripts",
    "episodic": "Notes",
    "semantic": "Facts",
    "procedural": "Lessons",
}


def memory_cases(analysis: dict) -> list[Path]:
    arms = analysis["arms"]
    return count_chart(
        OUT,
        f"{PREFIX}-memory-cases",
        categories=list(SHORT.values()),
        series=[
            ("Need memory", [arms[a]["memory"]["dependent"]["resolved"] for a in SHORT]),
            (
                "Afternoons only",
                [arms[a]["memory"]["preference_by_time"]["afternoon"]["resolved"] for a in SHORT],
            ),
        ],
        units="Cases resolved",
        sample_size="50 need memory; 9 of them afternoons only",
        footnote="Mornings only pass anyway: the first free slot is a morning",
    )


def tokens_by_position(analysis: dict) -> list[Path]:
    arms = analysis["arms"]
    positions = sorted(arms["transcripts"]["memory"]["input_by_position"], key=int)
    return count_chart(
        OUT,
        f"{PREFIX}-tokens",
        categories=[f"Case {p}" for p in positions],
        series=[
            (
                "Past transcripts",
                [arms["transcripts"]["memory"]["input_by_position"][p] for p in positions],
            ),
            (
                "Notes, recalled",
                [arms["episodic"]["memory"]["input_by_position"][p] for p in positions],
            ),
        ],
        units="Input tokens a case",
        sample_size="128 test cases; a customer's cases 1 to 5",
        footnote="No memory reads about 11,700 tokens a case at every position",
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
        sample_size="128 test cases each",
        highlight_index=0,
        footnote="Every input token at the full rate",
    )


def main() -> None:
    analysis = json.loads((HERE / "results" / "analysis.json").read_text(encoding="utf-8"))
    paths = [
        *resolved_chart(analysis, LABELS, OUT, f"{PREFIX}-resolved"),
        *memory_cases(analysis),
        *tokens_by_position(analysis),
        *cost(analysis),
    ]
    for path in paths:
        print(path)


if __name__ == "__main__":
    main()
