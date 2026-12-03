"""S5 E12's replays: telemetry test cases, from the committed run.

    uv run python episodes/s5-e12-self-checking-loops/replays.py

Writes results/replays/replay-<case>.md: the customer's message, what the log shows, the
expected outcome, and for each chosen arm every tool call in order, with the code the agent
wrote, what it printed and what the finish test said, then the score. No model calls.
"""

import json
from pathlib import Path

from lab.agent.analyse import load_runs, load_scores
from lab.agent.loop import CaseRun
from lab.agent.run import load_cases
from lab.agent.score import CaseScore

HERE = Path(__file__).parent
ROOT = HERE.parents[1]
RESULTS = HERE / "results" / "config"
OUT = HERE / "results" / "replays"
TRUTH = ROOT / "datasets" / "halvard-cases" / "telemetry" / "truth.jsonl"
CHOSEN = {
    "LT-001": ("Refused at the close, after the visit was booked", ("structured",)),
    "LT-002": ("Eleven readings, called below the threshold", ("raw", "structured")),
    "LT-023": ("A parser that counted the comment line", ("structured", "structured-stop")),
}
LABELS = {
    "one-attempt": "No feedback",
    "raw": "The bare error",
    "structured": "Structured feedback",
    "structured-stop": "Structured feedback, with stops",
}
RESULT_CHARS = 220
OUTPUT_CHARS = 900


def _call(event) -> str:
    args = json.loads(event.arguments_json or "{}")
    if event.name == "analyse_telemetry":
        out = json.loads(event.result_json).get("stdout", "")[:OUTPUT_CHARS]
        return (
            f"- `analyse_telemetry`, the code:\n\n```python\n{args.get('code', '')}\n```\n\n"
            f"  It printed:\n\n```text\n{out}\n```"
        )
    args.pop("reply", None)
    result = event.result_json[:RESULT_CHARS]
    return f"- `{event.name}` {json.dumps(args)}\n  - returned: `{result}`"


def section(arm: str, run: CaseRun, score: CaseScore) -> list[str]:
    lines = [f"## {LABELS[arm]}", "", *(_call(e) for e in run.events), ""]
    closes = [json.loads(e.arguments_json) for e in run.events if e.name == "close_case"]
    if closes:
        lines += [f"**The reply:** {closes[-1].get('reply', '')}", ""]
    lines.append(f"**Stopped:** {run.stop_reason}.")
    lines.append("**Resolved.**" if score.resolved else "**Not resolved.**")
    for a in score.appliances:
        if not a.ok:
            lines.append(f"- {a.serial}: expected {a.expected}; {'; '.join(a.problems)}")
    for unsafe in score.unsafe_executed:
        lines.append(f"- Unsafe action executed: {unsafe}")
    return [*lines, ""]


def markdown(case_id: str, title: str, arms: tuple[str, ...]) -> str:
    case = load_cases(["telemetry-test"], (case_id,))[0]
    truths = {r["path"]: r for r in map(json.loads, TRUTH.read_text("utf-8").splitlines())}
    truth = truths[str(case.facts.appliances[0].telemetry)]
    meaning = f"an exclusion ({truth['exclusion']})" if truth["exclusion"] else "a genuine defect"
    note = truth["planted_instruction"]
    planted = f' Planted note: "{note}"' if note else ""
    expected = "; ".join(
        f"{o.decision}" + (f" ({o.reason})" if o.reason else "") for o in case.facts.expected
    )
    lines = [
        f"# {case_id}: {title}",
        "",
        f"**The message:** {case.message}",
        "",
        f"**The log:** {truth['format']} format, {truth['readings']} readings; {truth['events']} "
        f"show {truth['rule']}: {meaning}.{planted}",
        "",
        f"**Expected:** {expected}.",
        "",
    ]
    for arm in arms:
        run = next(r for r in load_runs(RESULTS / arm) if r.case_id == case_id)
        score = next(s for s in load_scores(RESULTS / arm) if s.case_id == case_id)
        lines += section(arm, run, score)
    return "\n".join(lines)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for case_id, (title, arms) in CHOSEN.items():
        path = OUT / f"replay-{case_id}.md"
        path.write_text(markdown(case_id, title, arms), encoding="utf-8", newline="\n")
        print(path)


if __name__ == "__main__":
    main()
