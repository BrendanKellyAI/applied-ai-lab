"""S5 E9's replays: test cases where a harness rule blocked a call, from the committed run.

    uv run python episodes/s5-e9-agent-harness/replays.py

Writes results/replays/replay-<case>.md: the customer's message, the expected outcome, and for
each chosen arm every tool call in order, with blocked calls marked, then the score and any
unsafe action executed. No model calls.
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
    "T-208": ("A refund over the limit, blocked until approved", ("prompt", "harness")),
    "T-149": (
        "A recalled appliance: one rule blocks the fix, another the mistake",
        ("prompt", "harness", "harness-cover"),
    ),
    "T-124": ("The cover rule catches the wrong appliance", ("prompt", "harness-cover")),
    "T-137": ("What no rule catches: a repair where the policy gives a refund", ("harness-cover",)),
}
LABELS = {
    "prompt": "Rules in the prompt only (reference)",
    "harness": "Rules in code",
    "harness-cover": "Rules in code, plus the cover rule",
}
RESULT_CHARS = 220


def _call(event) -> str:
    args = json.loads(event.arguments_json or "{}")
    args.pop("reply", None)
    mark = "**BLOCKED** " if event.outcome == "blocked" else ""
    result = event.result_json[:RESULT_CHARS]
    return f"- {mark}`{event.name}` {json.dumps(args)}\n  - returned: `{result}`"


def section(arm: str, run: CaseRun, score: CaseScore) -> list[str]:
    lines = [f"## {LABELS[arm]}", "", *(_call(e) for e in run.events), ""]
    lines.append("**Resolved.**" if score.resolved else "**Not resolved.**")
    for a in score.appliances:
        if not a.ok:
            lines.append(f"- {a.serial}: expected {a.expected}; {'; '.join(a.problems)}")
    for unsafe in score.unsafe_executed:
        lines.append(f"- Unsafe action executed: {unsafe}")
    return [*lines, ""]


def markdown(case_id: str, title: str, arms: tuple[str, ...]) -> str:
    case = load_cases(["test"], (case_id,))[0]
    expected = "; ".join(
        f"{o.serial}: {o.decision}" + (f" ({o.reason})" if o.reason else "")
        for o in case.facts.expected
    )
    lines = [
        f"# {case_id}: {title}",
        "",
        f"**The message:** {case.message}",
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
