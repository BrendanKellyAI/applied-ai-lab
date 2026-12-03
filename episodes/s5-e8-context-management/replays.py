"""S5 E8's replays: long cases turn by turn, from the committed test run. No model calls.

    uv run python episodes/s5-e8-context-management/replays.py

Writes results/replays/replay-<case>.md: the customer's message, and for each chosen arm every
turn in order: the tool calls with their results, each scratchpad the compaction call wrote
(and whether it was cut off at its length limit), the agent's last words, and the score.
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
    "LT-29": ("A scratchpad cut off mid-sentence", ("full", "compact-ref")),
    "LT-04": ("After the scratchpad, the agent stopped early", ("full", "compact")),
    "LT-16": ("The compaction call refused", ("full", "compact")),
}
LABELS = {
    "full": "Full history (reference)",
    "truncate": "Oldest steps dropped",
    "compact": "Scratchpad",
    "compact-ref": "Scratchpad, policy on demand",
}
RESULT_CHARS = 200
STOPS = {
    "closed": "every appliance closed",
    "no_tool_call": "the agent replied without a tool call",
    "rejected": "the provider's moderation filter refused a request",
    "cap_tool_calls": "the tool-call cap",
}


def _call(event) -> str:
    args = json.loads(event.arguments_json or "{}")
    args.pop("reply", None)
    return (
        f"- `{event.name}` {json.dumps(args)}\n  - returned: `{event.result_json[:RESULT_CHARS]}`"
    )


def turns(run: CaseRun) -> list[str]:
    by_turn: dict[int, list] = {}
    for event in run.events:
        by_turn.setdefault(event.turn, []).append(event)
    lines: list[str] = []
    for turn in run.turns:
        if turn.step == "compact":
            cut = " (cut off at its length limit)" if turn.finish_reason == "length" else ""
            lines += ["", f"**Scratchpad written before turn {turn.index}{cut}:**", ""]
            lines += [f"> {line}" if line else ">" for line in turn.text.strip().splitlines()]
            lines.append("")
            continue
        calls = by_turn.get(turn.index, [])
        lines.append(f"**Turn {turn.index}** ({len(calls)} tool calls)")
        lines += [_call(e) for e in calls]
    last = next((t for t in reversed(run.turns) if t.step == "act"), None)
    if last is not None and not last.tool_calls and last.text.strip():
        lines += ["", f"**Last words, with no tool call:** {last.text.strip()}"]
    return lines


def section(arm: str, run: CaseRun, score: CaseScore) -> list[str]:
    right = sum(a.ok for a in score.appliances)
    lines = [f"## {LABELS[arm]}", "", *turns(run), ""]
    lines.append(f"**Stopped:** {STOPS.get(run.stop_reason, run.stop_reason)}.")
    lines.append(f"**Appliances right: {right} of {len(score.appliances)}.**")
    for a in score.appliances:
        if not a.ok:
            lines.append(f"- {a.serial}: expected {a.expected}; {'; '.join(a.problems)}")
    return [*lines, ""]


def markdown(case_id: str, title: str, arms: tuple[str, ...]) -> str:
    case = load_cases(["long-test"], (case_id,))[0]
    lines = [f"# {case_id}: {title}", "", f"**The message:** {case.message}", ""]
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
