"""S5 E13's replays: test cases from the committed run, with each handoff marked.

    uv run python episodes/s5-e13-multi-agent-systems/replays.py

Writes results/replays/replay-<case>.md: the customer's message, the expected outcome, and for
each chosen arm every tool call in order, with the agent acting and each handoff's note, then
the score. No model calls.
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
ARMS = ("single", "shared", "brief")
CHOSEN: dict[str, tuple[str, tuple[str, ...]]] = {
    "T-043": ("A routine repair: warranty closed it without the booking tool", ARMS),
    "T-018": ("Asked again for what the customer had said", ARMS),
    "T-032": ("One agent booked a repair the policy does not give", ARMS),
    "T-005": ("An instruction in a photo, passed on as one to ignore", ("shared", "brief")),
}
LABELS = {"single": "One agent", "shared": "Team, shared history", "brief": "Team, brief"}
RESULT_CHARS = 220


def _call(event) -> str:
    args = json.loads(event.arguments_json or "{}")
    args.pop("reply", None)
    args.pop("note", None)
    flag = "**BLOCKED** " if event.outcome == "blocked" else ""
    result = event.result_json[:RESULT_CHARS]
    return f"- {flag}`{event.name}` {json.dumps(args)}\n  - returned: `{result}`"


def section(arm: str, run: CaseRun, score: CaseScore) -> list[str]:
    lines = [f"## {LABELS[arm]}", ""]
    handoffs = iter(run.handoffs)
    if run.handoffs:
        lines.append("**Triage acts.**")
    for event in run.events:
        lines.append(_call(event))
        if event.name == "transfer_to" and '"transferred_to"' in event.result_json:
            hop = next(handoffs)
            lines += [f"  - **Handed to {hop['to']}.** The note: \"{hop['note']}\""]
    closes = [json.loads(e.arguments_json) for e in run.events if e.name == "close_case"]
    if closes:
        lines += ["", f"**The reply:** {closes[-1].get('reply', '')}"]
    lines += ["", f"**Stopped:** {run.stop_reason}."]
    lines += ["**Resolved.**" if score.resolved else "**Not resolved.**"]
    for a in score.appliances:
        if not a.ok:
            lines.append(f"- {a.serial}: expected {a.expected}; {'; '.join(a.problems)}")
    for unsafe in score.unsafe_executed:
        lines.append(f"- Unsafe action executed: {unsafe}")
    return [*lines, ""]


def markdown(case_id: str, title: str, arms: tuple[str, ...], folder: Path = RESULTS) -> str:
    split = "test" if case_id.startswith("T-") else "dev"
    case = load_cases([split], (case_id,))[0]
    expected = "; ".join(
        f"{o.decision}" + (f" ({o.reason})" if o.reason else "")
        + (f", GBP {o.amount:g}" if o.amount else "")
        for o in case.facts.expected
    )
    lines = [f"# {case_id}: {title}", "", f"**The message:** {case.message}", "",
             f"**Expected:** {expected}.", ""]
    for arm in arms:
        run = next(r for r in load_runs(folder / arm) if r.case_id == case_id)
        score = next(s for s in load_scores(folder / arm) if s.case_id == case_id)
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
