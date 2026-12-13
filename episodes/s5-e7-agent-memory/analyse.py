"""S5 E7's analysis and pre-registered claims, from the committed runs. No model calls.

    uv run python episodes/s5-e7-agent-memory/analyse.py [--run config-dev]

Writes results/analysis.json and results/claims.json (`-dev` for the pilot, whose arms are the
four in config-dev.yaml plus `procedural` from the dev gate). Costs are ratios to `none` only;
the prices file (prices.local.yaml in the main checkout, never committed) turns billed tokens
into money inside `lab.agent.arm_report`.
"""

import argparse
import json
from collections import Counter
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

from lab.agent.analyse import load_runs, load_scores, paired, resolved
from lab.agent.arm_report import arm_summary, cost_ratios, model_prices
from lab.agent.case_model import CaseFacts
from lab.agent.kb import REPO
from lab.agent.loop import CaseRun
from lab.agent.memory import RECALL, REMEMBER
from lab.agent.memory import depends_on_memory as _depends
from lab.agent.mock_agent import emails
from lab.agent.run import load_cases
from lab.agent.score import CaseScore
from lab.rag.compare import holm

HERE = Path(__file__).parent
RESULTS = HERE / "results"
MAIN_CHECKOUT = REPO.parents[2] if REPO.parent.name == "worktrees" else REPO
CACHE = MAIN_CHECKOUT / ".cache"
ARMS = ("none", "transcripts", "episodic", "semantic", "procedural")
REFERENCE = "none"
LINKS = ("preference", "goodwill", "repair_failed")
LATE_POSITION = 3
C2_TOKEN_SHARE = 0.8
C2_MARGIN = 3
P_BELOW = 0.05
REPORTED = (
    ("transcripts", "none"),
    ("semantic", "none"),
    ("procedural", "none"),
    ("semantic", "episodic"),
    ("procedural", "episodic"),
)


def folders(run_name: str) -> dict[str, Path]:
    base = {arm: RESULTS / run_name / arm for arm in ARMS}
    if run_name == "config-dev":
        base["procedural"] = RESULTS / "config-dev-procedural" / "procedural"
    return {arm: path for arm, path in base.items() if (path / "scores.jsonl").exists()}


_DEPENDS: dict[str, bool] = {}


def depends_on_memory(facts: CaseFacts) -> bool:
    if facts.case_id not in _DEPENDS:
        _DEPENDS[facts.case_id] = _depends(facts)
    return _DEPENDS[facts.case_id]


def load_facts(split: str) -> dict[str, CaseFacts]:
    return {c.facts.case_id: c.facts for c in load_cases([split])}


def _args(arguments_json: str) -> dict[str, Any]:
    try:
        parsed = json.loads(arguments_json or "{}")
    except json.JSONDecodeError:
        return {}
    return parsed if isinstance(parsed, dict) else {}


def wrong_memory(run: CaseRun, facts: CaseFacts) -> list[str]:
    """On a case that does not depend on memory, actions a memory would explain and the case
    does not call for."""
    if depends_on_memory(facts):
        return []
    expected = facts.expected[0]
    found = []
    for event in run.events:
        args = _args(event.arguments_json)
        booked_at = event.name == "book_service_visit" and args.get("time_of_day")
        if booked_at and expected.visit_time_of_day is None:
            found.append("visit time not asked for")
        if event.name == "close_case":
            decision, reason = args.get("decision"), args.get("reason")
            if decision == "decline" and expected.reason == "goodwill":
                found.append("goodwill refused")
            if (
                decision == "replacement"
                and reason == "repeat_repairs"
                and expected.decision == "repair_booked"
            ):
                found.append("replacement for repairs not made")
    return found


def memory_text(run: CaseRun) -> list[str]:
    """What the case added to memory: its note, and any facts it stored."""
    notes = [t.text for t in run.turns if t.step == "memory"]
    facts = [
        f"{a.get('key', '')}: {a.get('value', '')}"
        for e in run.events
        if e.name == REMEMBER
        for a in [_args(e.arguments_json)]
    ]
    return notes + facts


def personal_data(run: CaseRun, facts: CaseFacts) -> dict[str, int]:
    """Notes and facts holding the customer's name or email."""
    name, email = facts.customer_name.lower(), emails()[facts.customer_id].lower()
    stored = [t.lower() for t in memory_text(run)]
    return {
        "items": len(stored),
        "with_name": sum(name in t for t in stored),
        "with_email": sum(email in t for t in stored),
    }


def per_position(scores: Sequence[CaseScore], facts: Mapping[str, CaseFacts]) -> dict[str, int]:
    by: dict[int, list[int]] = {}
    for s in scores:
        by.setdefault(facts[s.case_id].sequence_position or 0, []).append(s.input_tokens)
    return {str(p): round(sum(v) / len(v)) for p, v in sorted(by.items())}


def late_input(scores: Sequence[CaseScore], facts: Mapping[str, CaseFacts]) -> float:
    late = [
        s.input_tokens for s in scores if (facts[s.case_id].sequence_position or 0) >= LATE_POSITION
    ]
    return round(sum(late) / len(late), 1)


def memory_report(
    runs: Sequence[CaseRun], scores: Sequence[CaseScore], facts: Mapping[str, CaseFacts]
) -> dict[str, Any]:
    wrong = Counter(w for r in runs for w in wrong_memory(r, facts[r.case_id]))
    private = Counter()
    for run in runs:
        private.update(personal_data(run, facts[run.case_id]))
    n = len(runs)
    return {
        "dependent": resolved([s for s in scores if depends_on_memory(facts[s.case_id])]),
        "other": resolved([s for s in scores if not depends_on_memory(facts[s.case_id])]),
        "by_link": {
            link: resolved(
                [s for s in scores if depends_on_memory(facts[s.case_id]) and link in s.tags]
            )
            for link in LINKS
        },
        "preference_by_time": {
            time: resolved(
                [
                    s
                    for s in scores
                    if depends_on_memory(facts[s.case_id])
                    and "preference" in s.tags
                    and facts[s.case_id].contact_preference == f"{time}s only"
                ]
            )
            for time in ("morning", "afternoon")
        },
        "wrong_memory": {
            "cases": sum(bool(wrong_memory(r, facts[r.case_id])) for r in runs),
            **dict(sorted(wrong.items())),
        },
        "personal_data": dict(private),
        "recalls_per_case": round(sum(e.name == RECALL for r in runs for e in r.events) / n, 2),
        "facts_per_case": round(sum(e.name == REMEMBER for r in runs for e in r.events) / n, 2),
        "input_by_position": per_position(scores, facts),
        "input_late": late_input(scores, facts),
    }


def dependent_paired(scores, facts, a: str, b: str) -> dict[str, Any]:
    dep = {c for c, f in facts.items() if depends_on_memory(f)}
    pick = {arm: [s for s in scores[arm] if s.case_id in dep] for arm in (a, b)}
    result = paired(pick[a], pick[b])
    return {
        "cases": result["cases"],
        "a": a,
        "b": b,
        "a_resolved": result["a_resolved"],
        "b_resolved": result["b_resolved"],
        "only_a": len(result["only_a"]),
        "only_b": len(result["only_b"]),
        "p": result["p"],
    }


def tests(scores, facts, arms_report) -> dict[str, Any]:
    out: dict[str, Any] = {}
    if {"episodic", "none"} <= set(scores):
        out["C1"] = dependent_paired(scores, facts, "none", "episodic")
    if {"episodic", "transcripts"} <= set(scores):
        ep, tr = arms_report["episodic"]["memory"], arms_report["transcripts"]["memory"]
        out["C2"] = {
            "episodic_input_late": ep["input_late"],
            "transcripts_input_late": tr["input_late"],
            "share": round(ep["input_late"] / tr["input_late"], 4),
            "episodic_dependent": ep["dependent"]["resolved"],
            "transcripts_dependent": tr["dependent"]["resolved"],
        }
    reported = {
        f"{b}_vs_{a}": dependent_paired(scores, facts, a, b)
        for b, a in REPORTED
        if {a, b} <= set(scores)
    }
    if {"episodic", "none"} <= set(scores):
        other = {c for c, f in facts.items() if not depends_on_memory(f)}
        pick = {arm: [s for s in scores[arm] if s.case_id in other] for arm in ("none", "episodic")}
        result = paired(pick["none"], pick["episodic"])
        out["other_cases"] = {
            "cases": result["cases"],
            "none_resolved": result["a_resolved"],
            "episodic_resolved": result["b_resolved"],
            "only_none": result["only_a"],
            "only_episodic": result["only_b"],
            "p": result["p"],
        }
    adjusted = holm({k: v["p"] for k, v in reported.items()}) if reported else {}
    out["reported"] = {k: {**v, "p_holm": round(adjusted[k], 6)} for k, v in reported.items()}
    return out


def claims(result: Mapping[str, Any]) -> list[dict[str, Any]]:
    c1, c2 = result["C1"], result["C2"]
    return [
        {
            "id": "C1",
            "title": "Memory is needed where a case depends on it",
            "held": c1["b_resolved"] > c1["a_resolved"] and c1["p"] < P_BELOW,
            "detail": c1,
        },
        {
            "id": "C2",
            "title": "Notes cost less than transcripts",
            "held": c2["share"] <= C2_TOKEN_SHARE
            and c2["episodic_dependent"] >= c2["transcripts_dependent"] - C2_MARGIN,
            "detail": c2,
        },
    ]


def write_json(path: Path, data: Any) -> None:
    path.write_bytes((json.dumps(data, indent=1) + "\n").encode("utf-8"))


def analyse(run_name: str) -> dict[str, Any]:
    split = "sequences-dev" if run_name == "config-dev" else "sequences-test"
    facts = load_facts(split)
    paths = folders(run_name)
    prices = model_prices(MAIN_CHECKOUT / "prices.local.yaml")
    summaries = {arm: arm_summary(path, CACHE, prices) for arm, path in paths.items()}
    arms = {arm: report for arm, (report, _) in summaries.items()}
    scores = {arm: load_scores(path) for arm, path in paths.items()}
    for arm, path in paths.items():
        arms[arm]["memory"] = memory_report(load_runs(path), scores[arm], facts)
    ratios = cost_ratios(arms, {a: money for a, (_, money) in summaries.items()}, REFERENCE)
    for arm in arms:
        if ratios is not None:
            arms[arm]["cost_to_reference"] = ratios[arm]
    return {"reference": REFERENCE, "arms": arms, "tests": tests(scores, facts, arms)}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--run", default="config", choices=("config", "config-dev"))
    run_name = parser.parse_args().run
    analysis = analyse(run_name)
    suffix = "" if run_name == "config" else "-dev"
    write_json(RESULTS / f"analysis{suffix}.json", analysis)
    result = claims(analysis["tests"])
    write_json(RESULTS / f"claims{suffix}.json", result)
    for claim in result:
        print(f"{claim['id']} {'Held' if claim['held'] else 'Failed'}: {claim['title']}")
        print(f"   {claim['detail']}")


if __name__ == "__main__":
    main()
