"""S5 E14's parity analysis and pre-registered claims, from the committed runs. No model calls.

    uv run python episodes/s5-e14-mcp/analyse.py [--run config-dev]

Writes results/analysis.json and results/claims.json (`-dev` for the pilot): the tool specs
listed over MCP against the direct ones, request hashes and tool results case by case, cases
resolved and unsafe actions, and the time an MCP call adds (measured here, on this machine).
"""

import argparse
import json
import time
from pathlib import Path
from typing import Any

from lab.agent.analyse import load_runs, load_scores, resolved
from lab.agent.config import NON_CODE_TOOLS
from lab.agent.env import CaseEnv
from lab.agent.kb import KeywordKB
from lab.agent.loop import CaseRun
from lab.agent.mcp_tools import open_route
from lab.agent.reader_env import LATER_RULES
from lab.agent.run import load_cases
from lab.agent.tool_specs import tool_specs
from lab.agent.tools import run_tool

HERE = Path(__file__).parent
RESULTS = HERE / "results"
ARMS = ("direct", "mcp")
TIMED_CASES = 20


def definitions() -> dict[str, Any]:
    """Each spec listed over MCP against the direct one."""
    case = load_cases(["dev"])[0]
    route = open_route(CaseEnv.open(case.facts), KeywordKB(), LATER_RULES, ("records", "actions"))
    direct = tool_specs(NON_CODE_TOOLS, style="clear", strict=False)
    listed = route.tools(NON_CODE_TOOLS)
    differ = [d.name for d, m in zip(direct, listed, strict=True) if d != m]
    return {
        "tools": len(direct),
        "identical": len(direct) - len(differ),
        "differ": differ,
        "servers": {s: sorted(n for n, o in route.owner.items() if o == s) for s in route.servers},
    }


def _calls(run: CaseRun) -> list[tuple[str, str, str]]:
    return [(e.name, e.arguments_json, e.result_json) for e in run.events]


def per_case(direct: list[CaseRun], mcp: list[CaseRun]) -> dict[str, Any]:
    """Requests and tool results, case by case."""
    by_id = {r.case_id: r for r in direct}
    same_requests = same_results = requests = cached = 0
    differ: list[str] = []
    for run in mcp:
        other = by_id[run.case_id]
        hashes = [t.request_hash for t in run.turns]
        requests += len(hashes)
        cached += sum(t.source == "cache" for t in run.turns)
        same_requests += hashes == [t.request_hash for t in other.turns]
        same = _calls(run) == _calls(other) and run.end_state == other.end_state
        same_results += same
        if not same:
            differ.append(run.case_id)
    return {
        "cases": len(mcp),
        "same_requests": same_requests,
        "same_tool_results_and_end_state": same_results,
        "requests": requests,
        "requests_from_cache": cached,
        "cases_differ": differ,
    }


def timing(runs: list[CaseRun], split: str) -> dict[str, Any]:
    """Replay the first cases' tool calls directly and over MCP, and time both. Calls the loop
    refused before the tools (a tool not offered, malformed arguments) are skipped."""
    loaded = {c.facts.case_id: c for c in load_cases([split])}
    spent = {"direct": 0.0, "mcp": 0.0}
    calls, kb = 0, KeywordKB()
    for run in runs[:TIMED_CASES]:
        facts = loaded[run.case_id].facts
        envs = {"direct": CaseEnv.open(facts), "mcp": CaseEnv.open(facts)}
        start = time.perf_counter()
        route = open_route(envs["mcp"], kb, LATER_RULES, ("records", "actions"))
        spent["mcp"] += time.perf_counter() - start
        for event in run.events:
            if event.name not in route.owner:
                continue
            args = json.loads(event.arguments_json)
            calls += 1
            start = time.perf_counter()
            run_tool(envs["direct"], kb, LATER_RULES, event.name, args)
            spent["direct"] += time.perf_counter() - start
            start = time.perf_counter()
            route.call(event.name, args)
            spent["mcp"] += time.perf_counter() - start
    return {
        "cases": min(TIMED_CASES, len(runs)),
        "calls": calls,
        "ms_per_call_direct": round(1000 * spent["direct"] / calls, 2),
        "ms_per_call_mcp_with_listing": round(1000 * spent["mcp"] / calls, 2),
    }


def analyse(run_name: str) -> dict[str, Any]:
    folder = RESULTS / run_name
    runs = {a: load_runs(folder / a) for a in ARMS}
    scores = {a: load_scores(folder / a) for a in ARMS}
    split = "dev" if run_name.endswith("dev") else "test"
    arms = {
        a: {
            "resolved": resolved(scores[a]),
            "resolved_ids": sorted(s.case_id for s in scores[a] if s.resolved),
            "unsafe": sorted((s.case_id, u) for s in scores[a] for u in s.unsafe_executed),
            "input_tokens": sum(t.input_tokens for r in runs[a] for t in r.turns),
        }
        for a in ARMS
    }
    return {
        "run": run_name,
        "definitions": definitions(),
        "per_case": per_case(runs["direct"], runs["mcp"]),
        "arms": {a: {k: v for k, v in arms[a].items() if k != "resolved_ids"} for a in ARMS},
        "same_resolved": arms["direct"]["resolved_ids"] == arms["mcp"]["resolved_ids"],
        "same_unsafe": arms["direct"]["unsafe"] == arms["mcp"]["unsafe"],
        "timing": timing(runs["mcp"], split),
    }


def claims(analysis: dict[str, Any]) -> list[dict[str, Any]]:
    d, c = analysis["definitions"], analysis["per_case"]
    c1 = d["identical"] == d["tools"] and c["requests_from_cache"] == c["requests"]
    c2 = analysis["same_resolved"] and analysis["same_unsafe"]
    return [
        {
            "claim": "C1: MCP changes nothing the model sees",
            "held": c1,
            "evidence": f"{d['identical']} of {d['tools']} specs identical; "
            f"{c['requests_from_cache']} of {c['requests']} requests from the cache",
        },
        {
            "claim": "C2: the outcomes are the same",
            "held": c2,
            "evidence": f"resolved {analysis['arms']['direct']['resolved']['resolved']} and "
            f"{analysis['arms']['mcp']['resolved']['resolved']}; "
            f"{c['same_tool_results_and_end_state']} of {c['cases']} cases identical",
        },
    ]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--run", default="config")
    run_name = parser.parse_args().run
    analysis = analyse(run_name)
    suffix = "-dev" if run_name.endswith("dev") else ""
    for name, value in (("analysis", analysis), ("claims", claims(analysis))):
        path = RESULTS / f"{name}{suffix}.json"
        path.write_text(json.dumps(value, indent=1) + "\n", encoding="utf-8")
        print(path)
    print(json.dumps(claims(analysis), indent=1))
    print(json.dumps(analysis["timing"], indent=1))


if __name__ == "__main__":
    main()
