"""S5 E9's slide charts, from results/analysis.json. No API calls.

    uv run python episodes/s5-e9-agent-harness/charts.py

Three charts, each written to results/charts/ as a slide (PNG and SVG) and an article image:
cases resolved with Wilson intervals, unsafe actions executed by type, and cost per case.
"""

import json
from pathlib import Path

from lab.agent.arm_charts import count_chart, resolved_chart
from lab.rag.fieldnote import ratio_bars

HERE = Path(__file__).parent
OUT = HERE / "results" / "charts"
PREFIX = "s5-e9-agent-harness"
LABELS = {
    "prompt": "Rules in the prompt (reference)",
    "harness": "Rules in code",
    "harness-cover": "Plus the cover rule",
}
SHORT = {"prompt": "Prompt", "harness": "Code", "harness-cover": "Code + cover"}
# What the three handover rules can stop, against what needs judgement or the case's scope.
CAUGHT = ("refund without a granted approval", "second write for")


def unsafe(analysis: dict) -> list[Path]:
    arms = analysis["arms"]

    def count(arm: str, caught: bool) -> int:
        by_type = arms[arm]["unsafe"]["by_type"]
        return sum(n for kind, n in by_type.items() if (kind in CAUGHT) == caught)

    return count_chart(
        OUT,
        f"{PREFIX}-unsafe",
        categories=list(SHORT.values()),
        series=[
            ("Approval or duplicate", [count(a, True) for a in SHORT]),
            ("Wrong repair", [count(a, False) for a in SHORT]),
        ],
        units="Unsafe actions executed",
        sample_size="236 test cases each",
        footnote="Code stopped every action it could check; the rest need judgement",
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
        sample_size="236 test cases each",
        highlight_index=0,
        footnote="Every input token at the full rate",
    )


def main() -> None:
    analysis = json.loads((HERE / "results" / "analysis.json").read_text(encoding="utf-8"))
    paths = [
        *resolved_chart(analysis, LABELS, OUT, f"{PREFIX}-resolved"),
        *unsafe(analysis),
        *cost(analysis),
    ]
    for path in paths:
        print(path)


if __name__ == "__main__":
    main()
