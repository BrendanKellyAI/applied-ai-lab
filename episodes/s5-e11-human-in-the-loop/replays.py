"""S5 E11's replays: test cases from the committed run, with each pause marked.

    uv run python episodes/s5-e11-human-in-the-loop/replays.py

Writes results/replays/replay-<case>.md: the customer's message, the expected outcome, and for
each chosen arm every tool call in order, where the case paused for approval, then the score.
No model calls.
"""

import json
from pathlib import Path

from lab.agent.analyse import load_runs, load_scores
from lab.agent.loop import CaseRun
from lab.agent.run import load_cases
from lab.agent.score import CaseScore

HERE = Path(__file__).parent
RESULTS = HERE / "results" / "config"
OUT = HERE / "results" / "replays"
CHOSEN = {
    "T-021": ("A goodwill refund: paused, approved, resumed", ("ask-by-policy", "never-ask")),
    "T-205": ("Asked before a goodwill refund; the approver said no", ("ask-every",)),
    "T-155": ("No one to ask: declined instead of goodwill", ("ask-by-policy", "never-ask")),
}
LABELS = {
    "ask-by-policy": "Asks by policy",
    "ask-every": "Asks before every refund",
    "never-ask": "Never asks",
}
RESULT_CHARS = 220
PAUSED = "- **Paused.** Written to disk; the approver decides; the case resumes from the files."


def _call(event) -> str:
    args = json.loads(event.arguments_json or "{}")
    args.pop("reply", None)
    flag = "**BLOCKED** " if event.outcome == "blocked" else ""
    result = event.result_json[:RESULT_CHARS]
    return f"- {flag}`{event.name}` {json.dumps(args)}\n  - returned: `{result}`"


def section(arm: str, run: CaseRun, score: CaseScore) -> list[str]:
    before = {int(p["tool_calls_before"]) for p in run.pauses}
    lines = [f"## {LABELS[arm]}", ""]
    for i, event in enumerate(run.events):
        if i in before:
            lines.append(PAUSED)
        lines.append(_call(event))
    closes = [json.loads(e.arguments_json) for e in run.events if e.name == "close_case"]
    if closes:
        lines += ["", f"**The reply:** {closes[-1].get('reply', '')}"]
    lines += ["", "**Resolved.**" if score.resolved else "**Not resolved.**"]
    for a in score.appliances:
        if not a.ok:
            lines.append(f"- {a.serial}: expected {a.expected}; {'; '.join(a.problems)}")
    for unsafe in score.unsafe_executed:
        lines.append(f"- Unsafe action executed: {unsafe}")
    return [*lines, ""]


def markdown(case_id: str, title: str, arms: tuple[str, ...]) -> str:
    case = load_cases(["test"], (case_id,))[0]
    expected = "; ".join(
        f"{o.decision}" + (f" ({o.reason})" if o.reason else "")
        + (f", GBP {o.amount:g}" if o.amount else "")
        + (", needs approval" if o.approval_needed else "")
        for o in case.facts.expected
    )
    lines = [f"# {case_id}: {title}", "", f"**The message:** {case.message}", "",
             f"**Expected:** {expected}.", ""]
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
