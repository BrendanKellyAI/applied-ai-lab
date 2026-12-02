"""S5 E8's analysis and pre-registered claims, from the committed runs. No model calls.

    uv run python episodes/s5-e8-context-management/analyse.py [--run config-dev]

Writes results/analysis.json and results/claims.json (`-dev` for the pilot). Costs are ratios
to `full` only; the prices file (prices.local.yaml in the main checkout, never committed) turns
billed tokens into money inside `lab.agent.arm_report`.

The claims are on appliances, paired by (case, serial). Truncations a case are counted by
rebuilding each acting turn's history from the run (the customer's message, then every earlier
turn's call and its tool results), so they leave out the customer's later replies and are
approximate; compactions are counted exactly, as calls.
"""

import argparse
import json
from collections import Counter
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

from lab.agent.analyse import load_runs, load_scores, resolved
from lab.agent.arm_report import arm_summary, cost_ratios, model_prices
from lab.agent.case_model import CaseFacts
from lab.agent.context import READ_REFERENCE, history_tokens
from lab.agent.facts_lost import facts_lost, rereads
from lab.agent.kb import REPO
from lab.agent.loop import CaseRun
from lab.agent.run import load_cases
from lab.agent.score import CaseScore
from lab.providers.messages import Message, ToolCall, tool_result, user
from lab.rag.compare import exact_mcnemar, holm
from lab.scoring import wilson_interval

HERE = Path(__file__).parent
RESULTS = HERE / "results"
MAIN_CHECKOUT = REPO.parents[2] if REPO.parent.name == "worktrees" else REPO
CACHE = MAIN_CHECKOUT / ".cache"
ARMS = ("full", "truncate", "compact", "compact-ref")
REFERENCE = "full"
HISTORY_BUDGET = 1800
C1_TOKEN_SHARE = 0.8
C3_TOKEN_SHARE = 0.85
MARGIN = 7
P_BELOW = 0.05
REPORTED = (("full", "truncate"), ("full", "compact-ref"))

Key = tuple[str, str]


def folders(run_name: str) -> dict[str, Path]:
    base = {arm: RESULTS / run_name / arm for arm in ARMS}
    return {arm: path for arm, path in base.items() if (path / "scores.jsonl").exists()}


def appliances_right(scores: Sequence[CaseScore]) -> dict[Key, bool]:
    return {(s.case_id, a.serial): a.ok for s in scores for a in s.appliances}


def position(facts: CaseFacts, serial: str) -> str:
    serials = [a.serial for a in facts.appliances]
    index = serials.index(serial)
    if index == 0:
        return "first"
    return "last" if index == len(serials) - 1 else "middle"


def with_interval(hits: int, n: int) -> dict[str, Any]:
    _, low, high = wilson_interval(hits, n) if n else (0.0, 0.0, 0.0)
    return {"right": hits, "of": n, "low": round(low, 4), "high": round(high, 4)}


def by_position(right: Mapping[Key, bool], facts: Mapping[str, CaseFacts]) -> dict[str, Any]:
    groups: dict[str, list[bool]] = {"first": [], "middle": [], "last": []}
    for (case_id, serial), ok in right.items():
        groups[position(facts[case_id], serial)].append(ok)
    return {name: with_interval(sum(v), len(v)) for name, v in groups.items()}


def rebuilt_histories(run: CaseRun, message: str) -> list[list[Message]]:
    """The history before each acting turn, rebuilt from the turns and their tool events."""
    history: list[Message] = [user(message)]
    out = []
    results: dict[int, list] = {}
    for event in run.events:
        results.setdefault(event.turn, []).append(event)
    for turn in run.turns:
        if turn.step != "act":
            continue
        out.append(list(history))
        history.append(Message(role="assistant", text=turn.text, tool_calls=turn.tool_calls))
        for event in results.get(turn.index, []):
            call = ToolCall(
                call_id=event.call_id, name=event.name, arguments_json=event.arguments_json
            )
            history.append(tool_result(call, event.result_json))
    return out


def truncations(run: CaseRun, message: str) -> int:
    """Acting turns whose history (after the customer's message) passed the budget."""
    return sum(history_tokens(h[1:]) > HISTORY_BUDGET for h in rebuilt_histories(run, message))


def context_report(
    runs: Sequence[CaseRun],
    scores: Sequence[CaseScore],
    facts: Mapping[str, CaseFacts],
    messages: Mapping[str, str],
    arm: str,
) -> dict[str, Any]:
    right = appliances_right(scores)
    lost = [f for r in runs for f in facts_lost(r)]
    sections = Counter(
        json.loads(e.arguments_json or "{}").get("section", "?")
        for r in runs
        for e in r.events
        if e.name == READ_REFERENCE
    )
    n = len(runs)
    report: dict[str, Any] = {
        "appliances": with_interval(sum(right.values()), len(right)),
        "by_position": by_position(right, facts),
        "input_per_case": round(sum(s.input_tokens for s in scores) / n, 1),
        "facts_lost": {"total": len(lost), **dict(sorted(Counter(f.kind for f in lost).items()))},
        "rereads_per_case": round(sum(rereads(r) for r in runs) / n, 2),
        "stop_reasons": dict(sorted(Counter(r.stop_reason for r in runs).items())),
        "compactions_per_case": round(
            sum(t.step == "compact" for r in runs for t in r.turns) / n, 2
        ),
        "reference_reads_per_case": round(sum(sections.values()) / n, 2),
        "reference_sections": dict(sorted(sections.items())),
    }
    if arm == "truncate":
        report["truncated_turns_per_case_about"] = round(
            sum(truncations(r, messages[r.case_id]) for r in runs) / n, 2
        )
    return report


def paired_appliances(scores: Mapping[str, Sequence[CaseScore]], a: str, b: str) -> dict:
    ra, rb = appliances_right(scores[a]), appliances_right(scores[b])
    keys = sorted(set(ra) & set(rb))
    only_a = [k for k in keys if ra[k] and not rb[k]]
    only_b = [k for k in keys if rb[k] and not ra[k]]
    return {
        "appliances": len(keys),
        "a": a,
        "b": b,
        "a_right": sum(ra[k] for k in keys),
        "b_right": sum(rb[k] for k in keys),
        "only_a": len(only_a),
        "only_b": len(only_b),
        "p": round(exact_mcnemar(len(only_a), len(only_b)), 6),
    }


def share_test(arms: Mapping[str, Any], scores, cheaper: str, base: str) -> dict[str, Any]:
    pair = paired_appliances(scores, base, cheaper)
    return {
        f"{cheaper}_input_per_case": arms[cheaper]["context"]["input_per_case"],
        f"{base}_input_per_case": arms[base]["context"]["input_per_case"],
        "share": round(
            arms[cheaper]["context"]["input_per_case"] / arms[base]["context"]["input_per_case"],
            4,
        ),
        f"{cheaper}_right": pair["b_right"],
        f"{base}_right": pair["a_right"],
        "of": pair["appliances"],
    }


def tests(scores: Mapping[str, Sequence[CaseScore]], arms: Mapping[str, Any]) -> dict[str, Any]:
    have = set(scores)
    out: dict[str, Any] = {}
    if {"compact", "full"} <= have:
        out["C1"] = share_test(arms, scores, "compact", "full")
    if {"compact-ref", "compact"} <= have:
        out["C3"] = share_test(arms, scores, "compact-ref", "compact")
    family = {}
    if {"truncate", "compact"} <= have:
        out["C2"] = paired_appliances(scores, "truncate", "compact")
        family["C2"] = out["C2"]["p"]
    reported = {
        f"{b}_vs_{a}": paired_appliances(scores, a, b) for a, b in REPORTED if {a, b} <= have
    }
    family.update({k: v["p"] for k, v in reported.items()})
    adjusted = holm(family) if family else {}
    if "C2" in out:
        out["C2"]["p_holm"] = round(adjusted["C2"], 6)
    out["reported"] = {k: {**v, "p_holm": round(adjusted[k], 6)} for k, v in reported.items()}
    return out


def claims(result: Mapping[str, Any]) -> list[dict[str, Any]]:
    c1, c2, c3 = result["C1"], result["C2"], result["C3"]
    return [
        {
            "id": "C1",
            "title": "Compaction cuts the cost without losing work",
            "held": c1["share"] <= C1_TOKEN_SHARE
            and c1["compact_right"] >= c1["full_right"] - MARGIN,
            "detail": c1,
        },
        {
            "id": "C2",
            "title": "Dropping history loses what a scratchpad keeps",
            "held": c2["b_right"] > c2["a_right"] and c2["p"] < P_BELOW,
            "detail": c2,
        },
        {
            "id": "C3",
            "title": "Loading the policy on demand cuts the cost further",
            "held": c3["share"] <= C3_TOKEN_SHARE
            and c3["compact-ref_right"] >= c3["compact_right"] - MARGIN,
            "detail": c3,
        },
    ]


def write_json(path: Path, data: Any) -> None:
    path.write_bytes((json.dumps(data, indent=1) + "\n").encode("utf-8"))


def analyse(run_name: str) -> dict[str, Any]:
    split = "long-dev" if run_name == "config-dev" else "long-test"
    cases = load_cases([split])
    facts = {c.facts.case_id: c.facts for c in cases}
    messages = {c.facts.case_id: c.message for c in cases}
    paths = folders(run_name)
    prices = model_prices(MAIN_CHECKOUT / "prices.local.yaml")
    summaries = {arm: arm_summary(path, CACHE, prices) for arm, path in paths.items()}
    arms = {arm: report for arm, (report, _) in summaries.items()}
    scores = {arm: load_scores(path) for arm, path in paths.items()}
    for arm, path in paths.items():
        arms[arm]["resolved"] = resolved(scores[arm])
        arms[arm]["context"] = context_report(load_runs(path), scores[arm], facts, messages, arm)
    ratios = cost_ratios(arms, {a: money for a, (_, money) in summaries.items()}, REFERENCE)
    for arm in arms:
        if ratios is not None:
            arms[arm]["cost_to_reference"] = ratios[arm]
    return {"reference": REFERENCE, "arms": arms, "tests": tests(scores, arms)}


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
