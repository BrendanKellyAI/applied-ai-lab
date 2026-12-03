"""S5 E8's slide charts, from results/analysis.json. No API calls.

    uv run python episodes/s5-e8-context-management/charts.py

Four charts, each written to results/charts/ as a slide (PNG and SVG) and an article image:
appliances right, appliances right by place in the customer's message, input tokens a case,
and cost per case with nothing cached and as billed.
"""

import json
from pathlib import Path

from lab.agent.arm_charts import count_chart
from lab.rag.fieldnote import ratio_bars

HERE = Path(__file__).parent
OUT = HERE / "results" / "charts"
PREFIX = "s5-e8-context-management"
LABELS = {
    "full": "Full history (reference)",
    "truncate": "Oldest steps dropped",
    "compact": "Scratchpad",
    "compact-ref": "Scratchpad, policy on demand",
}
SHORT = {
    "full": "Full",
    "truncate": "Truncate",
    "compact": "Scratchpad",
    "compact-ref": "Scratchpad + on demand",
}


def appliances(analysis: dict) -> list[Path]:
    arms = analysis["arms"]
    return count_chart(
        OUT,
        f"{PREFIX}-appliances",
        categories=list(SHORT.values()),
        series=[("Appliances right", [arms[a]["context"]["appliances"]["right"] for a in SHORT])],
        units="Appliances right, of 140",
        sample_size="28 long test cases, 140 appliances",
        footnote="Refused compaction calls end the case: 4 cases for Scratchpad, 10 for on demand",
    )


def by_position(analysis: dict) -> list[Path]:
    arms = analysis["arms"]
    places = ("first", "last")

    def share(arm: str, place: str) -> float:
        cell = arms[arm]["context"]["by_position"][place]
        return round(100 * cell["right"] / cell["of"], 1)

    return count_chart(
        OUT,
        f"{PREFIX}-by-position",
        categories=list(SHORT.values()),
        series=[(f"{p.title()} in the message", [share(a, p) for a in SHORT]) for p in places],
        units="Appliances right, %",
        sample_size="28 first and 28 last appliances (84 in the middle not shown)",
        footnote="Even with the full history, the last appliance is right least often",
    )


def tokens(analysis: dict) -> list[Path]:
    arms = analysis["arms"]
    return count_chart(
        OUT,
        f"{PREFIX}-tokens",
        categories=list(SHORT.values()),
        series=[
            ("Input tokens a case", [arms[a]["context"]["input_per_case"] for a in SHORT]),
        ],
        units="Input tokens a case",
        sample_size="28 long test cases each; compaction calls included",
        footnote="C1 mark: Scratchpad at most 0.8 of Full",
    )


def cost(analysis: dict) -> list[Path]:
    arms = analysis["arms"]
    paths = []
    for key, name, note in (
        ("per_case_if_nothing_cached", "cost", "Every input token at the full rate"),
        ("per_case", "cost-billed", "As billed: cached input at the cached rate"),
    ):
        rows = [(LABELS[a], round(arms[a]["cost_to_reference"][key], 2)) for a in LABELS]
        paths += ratio_bars(
            OUT,
            f"{PREFIX}-{name}",
            rows=rows,
            units="Model cost per case, multiple of the reference",
            sample_size="28 long test cases each",
            highlight_index=0,
            footnote=note,
        )
    return paths


def main() -> None:
    analysis = json.loads((HERE / "results" / "analysis.json").read_text(encoding="utf-8"))
    paths = [*appliances(analysis), *by_position(analysis), *tokens(analysis), *cost(analysis)]
    for path in paths:
        print(path)


if __name__ == "__main__":
    main()
