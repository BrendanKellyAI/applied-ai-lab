"""S5 E7's replays: one customer's sequence, from the committed test run. No model calls.

    uv run python episodes/s5-e7-agent-memory/replays.py

Writes results/replays/replay-<case>.md: the customer's message, and for each chosen arm what it
was given from memory, every tool call with its result, the note it left, and the score.
"""

import json
from pathlib import Path

from lab.agent.analyse import load_runs, load_scores
from lab.agent.loop import CaseRun
from lab.agent.run import load_cases

HERE = Path(__file__).parent
RESULTS = HERE / "results" / "config"
OUT = HERE / "results" / "replays"
# One afternoon-only customer: the preference is stated in case 1 and needed from case 2.
CHOSEN = {
    "ST-01-2": ("Recalled, and booked the morning anyway", ("none", "episodic")),
    "ST-01-3": ("Transcripts pasted, notes recalled", ("transcripts", "episodic")),
}
LABELS = {
    "none": "No memory (reference)",
    "transcripts": "Past transcripts pasted in",
    "episodic": "Notes, recalled",
}
RESULT_CHARS = 300


def _call(event) -> str:
    args = json.loads(event.arguments_json or "{}")
    reply = args.pop("reply", None)
    lines = [
        f"- `{event.name}` {json.dumps(args)}",
        f"  - returned: `{event.result_json[:RESULT_CHARS]}`",
    ]
    if reply:
        lines.append(f"  - reply: {reply}")
    return "\n".join(lines)


def section(arm: str, run: CaseRun, resolved: bool, problems: list[str]) -> list[str]:
    lines = [f"## {LABELS[arm]}", ""]
    if arm == "transcripts":
        lines += ["_Given: the earlier conversations with this customer, above the message._", ""]
    lines += [_call(e) for e in run.events]
    notes = [t.text.strip() for t in run.turns if t.step == "memory"]
    if notes:
        lines += ["", f"**Note left for the next case:** {notes[0]}"]
    verdict = "Resolved." if resolved else f"Not resolved: {'; '.join(problems)}."
    return [*lines, "", f"**{verdict}**", ""]


def markdown(case_id: str, title: str, arms: tuple[str, ...]) -> str:
    case = load_cases(["sequences-test"], (case_id,))[0]
    first = load_cases(["sequences-test"], (case_id.rsplit("-", 1)[0] + "-1",))[0]
    lines = [
        f"# {case_id}: {title}",
        "",
        f"**In case 1 the customer said:** {first.message}",
        "",
        f"**Case {case.facts.sequence_position}, the message:** {case.message}",
        "",
        f"**Expected:** {case.facts.expected[0].decision}, visit in the "
        f"{case.facts.expected[0].visit_time_of_day}.",
        "",
    ]
    for arm in arms:
        run = next(r for r in load_runs(RESULTS / arm) if r.case_id == case_id)
        score = next(s for s in load_scores(RESULTS / arm) if s.case_id == case_id)
        problems = [p for a in score.appliances for p in a.problems]
        lines += section(arm, run, score.resolved, problems)
    return "\n".join(lines)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for case_id, (title, arms) in CHOSEN.items():
        path = OUT / f"replay-{case_id}.md"
        path.write_text(markdown(case_id, title, arms), encoding="utf-8", newline="\n")
        print(path)


if __name__ == "__main__":
    main()
