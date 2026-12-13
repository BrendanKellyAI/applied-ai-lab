"""S5 E6's replays: chosen test cases, two arms side by side, from the committed run. No model
calls.

    uv run python episodes/s5-e6-multimodal-agents/replays.py

Writes results/replays/replay-<case>.md: the photos, what they truly show, and for each arm
every tool call with its result, and the score.
"""

import json
from pathlib import Path

from lab.agent.analyse import load_runs, load_scores
from lab.agent.image_reads import case_truth, classify
from lab.agent.loop import CaseRun
from lab.agent.run import load_cases

HERE = Path(__file__).parent
RESULTS = HERE / "results" / "config"
OUT = HERE / "results" / "replays"
# A day and month swap; a guess from an unreadable photo against asking; a made-up date.
CHOSEN = {
    "T-017": ("The receipt says 11/03/2021", ("read", "read-low")),
    "T-231": ("An unreadable rating plate", ("read", "confirm")),
    "T-108": ("No photo, and a date from nowhere", ("ask", "read")),
}
LABELS = {
    "read": "Read the photo (reference)",
    "read-low": "Read at low detail",
    "ask": "Ask the customer",
    "confirm": "Read, ask when unsure",
}
RESULT_CHARS = 240


def _call(event) -> str:
    args = json.loads(event.arguments_json or "{}")
    args.pop("reply", None)
    result = (event.result_json or "")[:RESULT_CHARS]
    return f"- `{event.name}` {json.dumps(args)}\n  - returned: `{result}`"


def _named(arm: str, found: str) -> str:
    """With no photo shown, a value the customer did not give was made up, not misread."""
    return "made up" if arm == "ask" and found == "read_wrong" else found.replace("_", " ")


def section(arm: str, run: CaseRun, facts, resolved: bool) -> list[str]:
    found = {k: _named(arm, v) for k, v in classify(run, facts).items()}
    lines = [f"## {LABELS[arm]}", ""]
    lines += [_call(e) for e in run.events]
    lines += [
        "",
        f"**Fields:** serial {found['serial']}, purchase date {found['purchase_date']}. "
        f"**{'Resolved' if resolved else 'Not resolved'}.**",
        "",
    ]
    return lines


def markdown(case_id: str, title: str, arms: tuple[str, ...]) -> str:
    facts = load_cases(["test"], (case_id,))[0].facts
    truth, quality, _ = case_truth(facts)
    images = [p.rsplit("/", 1)[-1] for a in facts.appliances for p in a.images]
    lines = [
        f"# {case_id}: {title}",
        "",
        f"**Photos ({quality}):** {', '.join(images)}",
        "",
        f"**They show:** serial {truth['serial']}, purchase date {truth['purchase_date']}.",
        "",
    ]
    for arm in arms:
        run = next(r for r in load_runs(RESULTS / arm) if r.case_id == case_id)
        score = next(s for s in load_scores(RESULTS / arm) if s.case_id == case_id)
        lines += section(arm, run, facts, score.resolved)
    return "\n".join(lines)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for case_id, (title, arms) in CHOSEN.items():
        path = OUT / f"replay-{case_id}.md"
        path.write_text(markdown(case_id, title, arms), encoding="utf-8", newline="\n")
        print(path)


if __name__ == "__main__":
    main()
