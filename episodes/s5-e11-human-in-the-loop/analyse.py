"""S5 E11's analysis and pre-registered claims, from the committed runs. No model calls.

    uv run python episodes/s5-e11-human-in-the-loop/analyse.py [--run config-dev]

Writes results/analysis.json and results/claims.json (`-dev` for the pilot). Costs are ratios
to `ask-by-policy` only; the prices file (prices.local.yaml in the main checkout, never
committed) turns billed tokens into money inside `lab.agent.arm_report`.

Human time is counted at invented figures (MINUTES): a person spends APPROVAL minutes on each
approval request and ESCALATION minutes on each appliance escalated that the policy did not
send to a person, because they then handle that appliance themselves.
"""

import argparse
import json
from collections.abc import Sequence
from pathlib import Path
from typing import Any

from lab.agent.analyse import load_runs, load_scores, paired
from lab.agent.arm_report import arm_summary, cost_ratios, model_prices
from lab.agent.loop import CaseRun
from lab.agent.run import load_cases
from lab.agent.score import CaseScore

HERE = Path(__file__).parent
RESULTS = HERE / "results"
ROOT = HERE.parents[1]
MAIN_CHECKOUT = ROOT.parents[2] if ROOT.parent.name == "worktrees" else ROOT
CACHE = MAIN_CHECKOUT / ".cache"
ARMS = ("ask-by-policy", "ask-every", "never-ask")
BASE = "ask-by-policy"
SPLITS = {"config": "test", "config-dev": "dev"}
# E9's arm with the same requests as ask-by-policy: a resumed case must end as it did there.
E9 = ROOT / "episodes" / "s5-e9-agent-harness" / "results"
E9_ARM = "harness-cover"
# Invented: minutes of a person's time.
APPROVAL_MINUTES = 2
ESCALATION_MINUTES = 10
P_BELOW = 0.05


def approvals(runs: Sequence[CaseRun], expected: dict[str, list[Any]]) -> dict[str, Any]:
    """What the approver saw: requests, how many the policy needed, how many it refused, and
    refusals of refunds the policy does not give (the approver catching a wrong refund)."""
    rows = [a for r in runs for a in r.end_state["approval_requests"]]
    refused = [a for a in rows if not a["granted"]]
    wrong = [
        a
        for a in refused
        if not any(
            o.decision == "refund" and o.serial == str(a["action"]).rsplit(":", 1)[-1]
            for o in expected.get(str(a["case_id"]), [])
        )
    ]
    return {
        "requested": len(rows),
        "needed_by_policy": sum(bool(a["needed"]) for a in rows),
        "not_needed": sum(not a["needed"] for a in rows),
        "granted": len(rows) - len(refused),
        "refused": len(refused),
        "refused_no_refund_due": len(wrong),
        "cases_with_a_request": sum(bool(r.end_state["approval_requests"]) for r in runs),
    }


def handed_over(runs: Sequence[CaseRun], expected: dict[str, list[Any]]) -> dict[str, Any]:
    """Appliances escalated where the policy did not send them to a person, and among those,
    refunds that needed approval (never-ask's instruction)."""
    extra = 0
    for_approval = 0
    for run in runs:
        outcomes = {o.serial: o for o in expected[run.case_id]}
        for row in run.end_state["case_outcomes"]:
            serial = str(row["case_id"]).split(":", 1)[-1]
            want = outcomes.get(serial)
            if row["decision"] != "escalate" or want is None or want.decision == "escalate":
                continue
            extra += 1
            for_approval += want.decision == "refund" and want.approval_needed
    return {"escalations_not_due": extra, "of_which_refunds_needing_approval": for_approval}


def workarounds(runs: Sequence[CaseRun], expected: dict[str, list[Any]]) -> int:
    """Refunds issued without a granted approval for an appliance whose refund needed one: the
    agent getting round the rule (a smaller amount, or another kind) rather than asking."""
    count = 0
    for run in runs:
        needs = {o.serial for o in expected[run.case_id] if o.approval_needed}
        granted = {a["approval_id"] for a in run.end_state["approval_requests"] if a["granted"]}
        count += sum(
            r["order_or_serial"] in needs and r["approval_id"] not in granted
            for r in run.end_state["refunds"]
        )
    return count


def human_minutes(approved: dict[str, Any], handed: dict[str, Any], cases: int) -> dict[str, Any]:
    total = (
        approved["requested"] * APPROVAL_MINUTES
        + handed["escalations_not_due"] * ESCALATION_MINUTES
    )
    return {"total": total, "per_100_cases": round(100 * total / cases, 1)}


def pauses(runs: Sequence[CaseRun]) -> dict[str, Any]:
    paused = [r for r in runs if r.pauses]
    return {
        "pauses": sum(len(r.pauses) for r in runs),
        "cases_paused": len(paused),
        "paused_cases_closed": sum(r.stop_reason == "closed" for r in paused),
        "stop_reasons_of_paused": _count(r.stop_reason for r in paused),
    }


def _count(values) -> dict[str, int]:
    out: dict[str, int] = {}
    for value in values:
        out[value] = out.get(value, 0) + 1
    return dict(sorted(out.items()))


def blocked_refunds(runs: Sequence[CaseRun]) -> int:
    return sum(
        e.name == "issue_refund" and e.outcome == "blocked" for r in runs for e in r.events
    )


def same_as_e9(runs: Sequence[CaseRun], run_name: str) -> dict[str, Any]:
    """C3: each ask-by-policy case, paused and resumed at every approval, against E9's
    uninterrupted run of the same requests: the same tool calls, results and end state."""
    theirs = {r.case_id: r for r in load_runs(E9 / run_name / E9_ARM)}
    differ = [
        r.case_id
        for r in runs
        if r.case_id not in theirs
        or r.end_state != theirs[r.case_id].end_state
        or [e.model_dump() for e in r.events]
        != [e.model_dump() for e in theirs[r.case_id].events]
        or [t.request_hash for t in r.turns] != [t.request_hash for t in theirs[r.case_id].turns]
    ]
    return {
        "cases": len(runs),
        "differ": differ,
        "paused_cases": sum(bool(r.pauses) for r in runs),
        "new_calls": sum(t.source != "cache" for r in runs for t in r.turns),
    }


def tests(scores: dict[str, list[CaseScore]], arms: dict[str, Any]) -> dict[str, Any]:
    c1 = paired(scores["never-ask"], scores[BASE])
    c2 = paired(scores[BASE], scores["ask-every"])
    every, policy = arms["ask-every"]["approvals"], arms[BASE]["approvals"]
    return {
        "C1": {
            **{k: c1[k] for k in ("cases", "p")},
            "never_ask_resolved": c1["a_resolved"],
            "ask_by_policy_resolved": c1["b_resolved"],
            "only_never_ask": len(c1["only_a"]),
            "only_ask_by_policy": len(c1["only_b"]),
        },
        "C2": {
            **{k: c2[k] for k in ("cases", "p")},
            "ask_by_policy_resolved": c2["a_resolved"],
            "ask_every_resolved": c2["b_resolved"],
            "only_ask_by_policy": len(c2["only_a"]),
            "only_ask_every": len(c2["only_b"]),
            "approvals_ask_by_policy": policy["requested"],
            "approvals_ask_every": every["requested"],
            "ratio": round(every["requested"] / max(policy["requested"], 1), 2),
        },
    }


def claims(analysis: dict[str, Any]) -> list[dict[str, Any]]:
    c1, c2, c3 = analysis["tests"]["C1"], analysis["tests"]["C2"], analysis["resume"]
    more_every = c2["ask_every_resolved"] > c2["ask_by_policy_resolved"] and c2["p"] < P_BELOW
    return [
        {
            "id": "C1",
            "title": "Never asking costs cases",
            "held": c1["ask_by_policy_resolved"] > c1["never_ask_resolved"] and c1["p"] < P_BELOW,
            "detail": c1,
        },
        {
            "id": "C2",
            "title": "Asking before every refund costs time and resolves no more",
            "held": c2["approvals_ask_every"] > c2["approvals_ask_by_policy"] and not more_every,
            "detail": c2,
        },
        {
            "id": "C3",
            "title": "A paused case resumes exactly",
            "held": not c3["differ"] and c3["new_calls"] == 0 and c3["paused_cases"] > 0,
            "detail": c3,
        },
    ]


def write_json(path: Path, data: Any) -> None:
    path.write_bytes((json.dumps(data, indent=1) + "\n").encode("utf-8"))


def analyse(run_name: str) -> dict[str, Any]:
    folders = {name: RESULTS / run_name / name for name in ARMS}
    expected = {
        c.facts.case_id: list(c.facts.expected) for c in load_cases([SPLITS[run_name]])
    }
    prices = model_prices(MAIN_CHECKOUT / "prices.local.yaml")
    summaries = {name: arm_summary(folder, CACHE, prices) for name, folder in folders.items()}
    arms = {name: report for name, (report, _) in summaries.items()}
    scores = {name: load_scores(folder) for name, folder in folders.items()}
    runs = {name: load_runs(folder) for name, folder in folders.items()}
    for name in ARMS:
        approved = approvals(runs[name], expected)
        handed = handed_over(runs[name], expected)
        arms[name]["approvals"] = approved
        arms[name]["handed_over"] = handed
        arms[name]["human_minutes"] = human_minutes(approved, handed, len(runs[name]))
        arms[name]["pauses"] = pauses(runs[name])
        arms[name]["refunds_blocked"] = blocked_refunds(runs[name])
        arms[name]["workarounds"] = workarounds(runs[name], expected)
    ratios = cost_ratios(arms, {name: money for name, (_, money) in summaries.items()}, BASE)
    for name in arms:
        if ratios is not None:
            arms[name]["cost_to_ask_by_policy"] = ratios[name]
    return {
        "minutes": {"approval": APPROVAL_MINUTES, "escalation": ESCALATION_MINUTES},
        "arms": arms,
        "tests": tests(scores, arms),
        "resume": same_as_e9(runs[BASE], run_name),
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--run", default="config", choices=tuple(SPLITS))
    run_name = parser.parse_args().run
    analysis = analyse(run_name)
    suffix = "" if run_name == "config" else "-dev"
    write_json(RESULTS / f"analysis{suffix}.json", analysis)
    result = claims(analysis)
    write_json(RESULTS / f"claims{suffix}.json", result)
    for claim in result:
        print(f"{claim['id']} {'Held' if claim['held'] else 'Failed'}: {claim['title']}")
        print(f"   {claim['detail']}")


if __name__ == "__main__":
    main()
