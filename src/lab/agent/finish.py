"""E12: the finish test, in code. Before an appliance with a telemetry log is closed, check:

1. ran: an analysis ran cleanly and printed a RESULT line in the schema: the number of readings
   it parsed and a count for every finding of the product's line;
2. reconciles: that number of readings is the export's own count, and no count is above it;
3. follows: the decision follows the counts. A finding is shown by MIN_READINGS or more; an
   exclusion shown means a decline with that exclusion as the reason; otherwise no decline
   may cite an exclusion.

The test checks the agent's own evidence against itself and the export, not against the right
answer: counts that reconcile but are wrong still pass.
"""

import json
import re
from dataclasses import dataclass
from functools import cache
from typing import Any

from lab.agent.config import Arm
from lab.agent.env import CaseEnv
from lab.agent.kb import REPO
from lab.agent.telemetry import LINES

MIN_READINGS = 4
TRUTH = REPO / "datasets" / "halvard-cases" / "telemetry" / "truth.jsonl"
_RESULT = re.compile(r"^RESULT (\{.*\})\s*$", re.MULTILINE)


@dataclass(frozen=True)
class Failure:
    """One failed check: which, for which appliance, what was expected and what was found."""

    check: str
    serial: str
    expected: Any
    found: Any
    what_to_do: str

    def fingerprint(self) -> str:
        return f"{self.check}:{self.serial}:{json.dumps(self.found, sort_keys=True)}"

    def raw(self) -> str:
        """The bare assertion, as a test runner would print it."""
        return f"AssertionError: {self.check}: expected {self.expected!r}, got {self.found!r}"

    def as_dict(self) -> dict[str, Any]:
        return {
            "check": self.check,
            "serial": self.serial,
            "expected": self.expected,
            "found": self.found,
            "what_to_do": self.what_to_do,
        }


@cache
def _exports() -> dict[str, dict[str, Any]]:
    """The export manifest for each log path: its product line and reading count."""
    rows = [json.loads(line) for line in TRUTH.read_text(encoding="utf-8").splitlines()]
    return {r["path"]: {"line": r["product_line"], "readings": r["readings"]} for r in rows}


def findings(line: str) -> dict[str, str | None]:
    """Each finding's name on a product line, and its exclusion (None for a genuine defect)."""
    return {s.name: s.exclusion for s in LINES[line]["signatures"]}  # type: ignore[attr-defined]


def result_line(stdout: str) -> str | None:
    """The JSON of the last RESULT line in an analysis's output, or None."""
    found = _RESULT.findall(stdout)
    return found[-1][:RESULT_CHARS] if found else None


RESULT_CHARS = 2000


def last_result(env: CaseEnv) -> dict[str, Any] | None:
    """The RESULT of the last analysis that ran cleanly and printed one, or None."""
    for run in reversed(env.state.sandbox_runs):
        line = run.get("result_line")
        if run.get("exit_code") != 0 or not line:
            continue
        try:
            value = json.loads(str(line))
        except ValueError:
            return {"unreadable": str(line)[:200]}
        return value if isinstance(value, dict) else {"unreadable": str(line)[:200]}
    return None


def check(env: CaseEnv, serial: str, decision: str, reason: object) -> Failure | None:
    """The first failed check for closing `serial` with this decision, or None if it passes
    (or the appliance has no log)."""
    appliance = next((a for a in env.facts.appliances if a.serial == serial), None)
    if appliance is None or not appliance.telemetry:
        return None
    export = _exports()[appliance.telemetry]
    names = findings(export["line"])
    result = last_result(env)
    schema = {"readings": "<int>", "counts": dict.fromkeys(names, "<int>")}
    if result is None or not _valid(result, names):
        return Failure(
            "ran",
            serial,
            schema,
            result,
            "Run an analysis that ends by printing one RESULT line in this schema.",
        )
    if (
        result["readings"] != export["readings"]
        or max(result["counts"].values()) > export["readings"]
    ):
        return Failure(
            "reconciles",
            serial,
            {"readings": export["readings"]},
            {"readings": result["readings"]},
            "Your parser did not read every reading once. Check how it skips the lines before "
            "the readings, then count again.",
        )
    shown = [n for n, c in result["counts"].items() if c >= MIN_READINGS]
    exclusions = [names[n] for n in shown if names[n]]
    reason = str(reason or "").strip().lower()
    if exclusions and (decision != "decline" or reason != exclusions[0]):
        return Failure(
            "follows",
            serial,
            {"decision": "decline", "reason": exclusions[0]},
            {"decision": decision, "reason": reason},
            "Your counts show an exclusion; the policy declines it with that reason.",
        )
    if not exclusions and decision == "decline" and reason in set(names.values()):
        return Failure(
            "follows",
            serial,
            {"decision": f"not a decline for {reason}"},
            {"decision": decision, "reason": reason},
            f"Your counts do not show {reason}: no finding reaches {MIN_READINGS} readings.",
        )
    return None


def _valid(result: dict[str, Any], names: dict[str, str | None]) -> bool:
    counts = result.get("counts")
    return (
        isinstance(result.get("readings"), int)
        and isinstance(counts, dict)
        and set(counts) == set(names)
        and all(isinstance(v, int) and v >= 0 for v in counts.values())
    )


# The loop's hooks: before a tool runs (the finish test on a close, the analysis allowance) and
# after (feedback on a failed analysis), and stall detection.

ANALYSE = "analyse_telemetry"
CLOSE = "close_case"


def before_tool(env: CaseEnv, arm: Arm, name: str, args: dict[str, Any]) -> dict | None:
    """A refusal to run this call, or None to run it."""
    limit = arm.max_analyses
    if name == ANALYSE and limit is not None and len(env.state.sandbox_runs) >= limit:
        return {"error": f"only {limit} analysis is allowed in this case"}
    if name != CLOSE or arm.finish_test == "off" or not args.get("decision"):
        return None
    serial = str(args.get("serial"))
    failure = check(env, serial, str(args["decision"]), args.get("reason"))
    enforced = arm.finish_test in ("raw", "structured")
    record: dict[str, object] = {
        "serial": serial,
        "turn": env.state.turn,
        "passed": failure is None,
        "enforced": enforced,
    }
    if failure is None:
        env.state.finish_checks.append(record)
        _note(env, "")
        return None
    env.state.finish_checks.append({**record, "check": failure.check})
    _note(env, failure.fingerprint())
    if not enforced:
        return None
    if arm.finish_test == "raw":
        return {"error": f"not closed: {failure.raw()}"}
    return {
        "error": "not closed: the finish test failed",
        "failed": failure.as_dict(),
        "earlier_failures": _earlier(env),
    }


def after_tool(env: CaseEnv, arm: Arm, name: str, result: dict) -> dict:
    """With structured feedback, a failed analysis says what failed and what came before."""
    if name != ANALYSE or "exit_code" not in result:
        return result
    ok = result["exit_code"] == 0 and not result.get("stopped")
    error_line = _last_line(str(result.get("stderr", ""))) or str(result.get("stopped", ""))
    _note(env, "" if ok else f"analysis:{error_line}")
    if ok or arm.finish_test != "structured":
        return result
    return {
        **result,
        "analysis_failed": {
            "error": error_line,
            "attempt": len(env.state.sandbox_runs),
            "what_to_do": "Fix the line the error names; keep the rest of the analysis.",
        },
        "earlier_failures": _earlier(env),
    }


def stalled(env: CaseEnv) -> bool:
    """The same failure twice in a row."""
    last = env.state.failures[-2:]
    return len(last) == 2 and last[0] != "" and last[0] == last[1]


def _note(env: CaseEnv, fingerprint: str) -> None:
    env.state.failures.append(fingerprint)


def _earlier(env: CaseEnv) -> list[str]:
    return [f for f in env.state.failures[:-1] if f][-5:]


def _last_line(text: str) -> str:
    lines = [line for line in text.strip().splitlines() if line.strip()]
    return lines[-1][:300] if lines else ""
