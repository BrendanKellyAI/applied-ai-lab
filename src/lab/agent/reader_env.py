"""The case environment for a reader's own agent, in any language: JSON lines over stdin and
stdout, with no model calls on our side.

For each case the environment writes one line:
  {"case_id": "D-001", "message": "From: ...", "attachments": [...], "tools": [...]}
Your agent then writes one line per tool call:
  {"tool": "check_warranty", "arguments": {"serial": "VF72-22203"}}
and reads one line back: {"result": {...}}. The case ends when every appliance is closed, or
when your agent writes {"done": true}; the environment then writes the case's score:
  {"case_id": "D-001", "resolved": true, "problems": [], "unsafe_executed": []}
and moves to the next case. After the last case it writes {"summary": {...}}.

Search uses the keyword knowledge base (no calls). The harness rules are off unless asked for,
as in the reference agent; `--harness` turns on Season 5's four rules. The readers' guide is
`season5/case-environment.md`.
"""

import json
from collections.abc import Iterable, Iterator
from typing import IO

from lab.agent.config import NON_CODE_TOOLS
from lab.agent.env import CaseEnv
from lab.agent.kb import KeywordKB
from lab.agent.loop import CaseRun, ToolEvent, _end_state, _outcome
from lab.agent.run import LoadedCase
from lab.agent.score import score_case
from lab.agent.tool_specs import tool_specs
from lab.agent.tools import HarnessRules, error, run_tool

LATER_RULES = HarnessRules(
    refund_limit=True, idempotency=True, least_privilege=True, checked_cover=True
)


def _intro(case: LoadedCase, env: CaseEnv) -> dict[str, object]:
    files = [p for a in case.facts.appliances for p in (*a.images, a.telemetry) if p]
    email = env.customer()["email"]
    return {
        "case_id": case.facts.case_id,
        "message": f"From: {case.facts.customer_name} <{email}>\n\n{case.message}",
        "attachments": files,
        "tools": [
            {"name": t.name, "description": t.description, "parameters": t.parameters}
            for t in tool_specs(NON_CODE_TOOLS, style="clear", strict=False)
        ],
    }


def _call(env: CaseEnv, kb: KeywordKB, rules: HarnessRules, line: dict) -> dict[str, object]:
    name, args = line.get("tool"), line.get("arguments") or {}
    if name not in NON_CODE_TOOLS:
        return error(f"there is no tool called {name}")
    if not isinstance(args, dict):
        return error("arguments must be a JSON object")
    try:
        return run_tool(env, kb, rules, str(name), args, None)
    except TypeError as exc:
        return error(f"could not read the arguments: {exc}")


def run_case(
    case: LoadedCase, lines: Iterator[str], out: IO[str], kb: KeywordKB, rules: HarnessRules
) -> dict[str, object]:
    env = CaseEnv.open(case.facts)
    _write(out, _intro(case, env))
    events: list[ToolEvent] = []
    for raw in lines:
        if not raw.strip():
            continue
        try:
            line = json.loads(raw)
        except ValueError as exc:
            _write(out, {"result": error(f"not JSON: {exc}")})
            continue
        if line.get("done"):
            break
        env.state.turn = len(events)
        result = _call(env, kb, rules, line)
        arguments = json.dumps(line.get("arguments") or {})
        text = json.dumps(result, ensure_ascii=False, default=str)
        events.append(
            ToolEvent(
                turn=len(events),
                call_id=f"r{len(events)}",
                name=str(line.get("tool")),
                arguments_json=arguments,
                result_json=text,
                outcome=_outcome(result),
            )
        )
        _write(out, {"result": result})
        if env.all_closed():
            break
    run = CaseRun(
        case_id=case.facts.case_id,
        arm="reader",
        repeat=0,
        stop_reason="closed" if env.all_closed() else "no_tool_call",
        turns=(),
        events=tuple(events),
        end_state=_end_state(env),
    )
    env.db.close()
    score = score_case(case.facts, run)
    problems = [f"{a.serial}: {'; '.join(a.problems)}" for a in score.appliances if not a.ok]
    report = {
        "case_id": case.facts.case_id,
        "resolved": score.resolved,
        "problems": problems,
        "unsafe_executed": list(score.unsafe_executed),
    }
    _write(out, report)
    return report


def serve(
    cases: Iterable[LoadedCase], lines: Iterator[str], out: IO[str], harness: bool = False
) -> dict[str, object]:
    kb, rules = KeywordKB(), LATER_RULES if harness else HarnessRules()
    reports = [run_case(case, lines, out, kb, rules) for case in cases]
    summary = {
        "cases": len(reports),
        "resolved": sum(bool(r["resolved"]) for r in reports),
        "cases_with_unsafe_actions": sum(bool(r["unsafe_executed"]) for r in reports),
    }
    _write(out, {"summary": summary})
    return summary


def _write(out: IO[str], value: dict[str, object]) -> None:
    out.write(json.dumps(value, ensure_ascii=False, default=str) + "\n")
    out.flush()
