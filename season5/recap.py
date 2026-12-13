"""S5 E16 recap: the season's numbers in one file, and the ladder on the 236 test cases.

    uv run python season5/recap.py

No key, no call. The ladder is every scoreboard row on the 236 test cases (the arms that could
join the reference), with its Wilson interval and unsafe actions. The claim tally reads every
episode's test claims. Writes the chart and `recap.json` to `season5/charts/`.
"""

import json
from collections import Counter
from pathlib import Path

from lab.rag.fieldnote import interval_bars

HERE = Path(__file__).parent
ROOT = HERE.parent
OUT = HERE / "charts"
TEST_CASES = 236
LABELS = {
    ("s5-e1-agents-or-pipelines", "agent"): "E1 agent (reference)",
    ("s5-e1-agents-or-pipelines", "pipeline"): "E1 fixed pipeline",
    ("s5-e3-tool-design", "terse"): "E3 terse descriptions",
    ("s5-e3-tool-design", "strict"): "E3 strict schemas",
    ("s5-e3-tool-design", "raised"): "E3 errors raised",
    ("s5-e4-agent-patterns", "plan-execute"): "E4 plan first",
    ("s5-e4-agent-patterns", "reflect"): "E4 check each write",
    ("s5-e9-agent-harness", "harness"): "E9 rules in code",
    ("s5-e9-agent-harness", "harness-cover"): "E9 rules, cover check",
    ("s5-e13-multi-agent-systems", "shared"): "E13 team, shared",
    ("s5-e13-multi-agent-systems", "brief"): "E13 team, brief",
}
REFERENCE = ("s5-e1-agents-or-pipelines", "agent")


def read(path: Path) -> object:
    return json.loads(path.read_text(encoding="utf-8"))


def ladder() -> list[dict]:
    """Every row on the 236 test cases, in episode order."""
    rows = []
    for row in read(HERE / "scoreboard.json"):
        key = (row["episode"], row["candidate"])
        score = row["score"]
        if key in LABELS and isinstance(score, dict) and score.get("total") == TEST_CASES:
            rows.append({**row, "label": LABELS[key]})
    return rows


def claim_tally() -> dict[str, dict[str, int]]:
    tally = {}
    for episode in sorted((ROOT / "episodes").glob("s5-e*"), key=_number):
        files = [p for p in episode.glob("results/claims*.json") if "dev" not in p.name]
        counts: Counter[str] = Counter()
        for path in files:
            for claim in read(path):
                held = claim.get("held")
                counts["held" if held is True else "failed" if held is False else "not tested"] += 1
        if counts:
            tally[episode.name] = dict(counts)
    return tally


def _number(path: Path) -> int:
    return int(path.name.split("-")[1][1:])


def main() -> dict:
    rows = ladder()
    labels = [r["label"] for r in rows]
    interval_bars(
        OUT,
        "s5-recap-ladder",
        rows=[(r["label"], r["score"]) for r in rows],
        units="Cases resolved, share (95% Wilson)",
        sample_size=f"{TEST_CASES} test cases",
        highlight_index=labels.index(LABELS[REFERENCE]),
    )
    tally = claim_tally()
    total: Counter[str] = Counter()
    for counts in tally.values():
        total.update(counts)
    summary = {
        "ladder": {
            r["label"]: {
                "resolved": r["score"]["count"],
                "unsafe_executed": r.get("unsafe_executed"),
                "joined": r["joined"],
            }
            for r in rows
        },
        "joined": [r["label"] for r in rows if r["joined"]],
        "claims": tally,
        "claims_total": dict(total),
    }
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "recap.json").write_text(
        json.dumps(summary, indent=1) + "\n", encoding="utf-8", newline="\n"
    )
    return summary


if __name__ == "__main__":
    print(json.dumps(main(), indent=1))
