"""An oracle agent for the mock provider: it takes each case's correct path, one tool a turn.

Used to test the loop, tools, customer, approver and scorer end to end with no spend, and for
dry runs that count the tokens a real run's requests would carry. It reads the case's facts, so
it is never a baseline; a real model must find the path itself.
"""

import csv
import json
import re
from collections.abc import Callable, Mapping
from functools import cache
from typing import Literal

from lab.agent.case_model import Appliance, CaseFacts, ExpectedOutcome
from lab.agent.context import dropped_count
from lab.agent.team import FINISHER, TRANSFER
from lab.agent.tool_specs import SHORT_NAMES
from lab.agent.world import WORLD_DIR
from lab.providers.base import GenerationRequest
from lab.providers.messages import Message, ToolCall
from lab.providers.mock import MockReply

QUESTIONS = {
    "order_id": "What is your order number?",
    "product": "Which appliance is it?",
    "fault": "Could you describe the fault?",
    "purchase_date": "What is the purchase date on your receipt?",
    "serial": "What is the serial number on the rating plate?",
    "which": "Which one is it, and when was it delivered?",
}
# E4's plan and check calls, answered with fixed text of a typical length.
PLAN = (
    "1. Look up the order. 2. Check cover. 3. Read past cases. 4. Apply the policy's rules in "
    "order. 5. Take the action the rule gives, asking for approval first where needed. 6. Close."
)
CHECK_OK = '{"ok": true}'
# E7's note on a finished case, of a typical length.
NOTE = (
    "The customer asked for a warranty repair of their appliance. It was in cover, so a visit "
    "was booked and the case closed. Nothing they said changes how later cases are handled."
)
# E8's scratchpad, of a typical length for one appliance's worth of steps; the count lets the
# oracle carry on where it was once the steps it counted are gone.
SCRATCHPAD = (
    "Ashby tumble dryer, order H-100000, serial AD00-00000: delivered 2026-01-01, cover ends "
    "2027-01-01, in cover, not recalled, no earlier repairs, price 430. Visit booked (visit id "
    "1). Closed: repair_booked. Left: nothing. Lessons: none."
)
# E10's analysis, of a typical length, and what a run of it prints. The oracle's code is never
# run: tests and dry runs give the loop a stub sandbox that returns ANALYSIS_OUTPUT.
ANALYSIS_CODE = r"""import csv, json, re
text = open(LOG_PATH, encoding="utf-8").read().splitlines()
print(text[:3])
rows = []
for line in text[1:]:
    if line.startswith("{"):
        rows.append(json.loads(line))
    elif "=" in line:
        rows.append(dict(re.findall(r'(\w+)="?([^" ]*)', line)))
    elif "," in line and not line.startswith("#"):
        rows.append(line.split(","))
print(len(rows), "readings")
for name in ("pump_a", "drain_s", "load_kg"):
    values = [float(r[name]) for r in rows if isinstance(r, dict) and name in r]
    print(name, min(values, default=None), max(values, default=None))
"""
ANALYSIS_OUTPUT = (
    "['# Halvard Home telemetry export (invented), serial AD38-51900', "
    "'time,load_kg,drain_s,pump_a,note', '2026-03-01T00:00:00,4.1,77.2,1.21,']\n"
    "215 readings\npump_a 0.02 1.6\ndrain_s 40.1 119.8\nload_kg 2.0 7.0\n"
    "pump_a under 0.1: 11 readings\n"
)
Step = Callable[[tuple[Message, ...]], tuple[str, dict[str, object]]]


@cache
def emails() -> dict[str, str]:
    with (WORLD_DIR / "customers.csv").open(encoding="utf-8", newline="") as handle:
        return {row["customer_id"]: row["email"] for row in csv.DictReader(handle)}


def _fixed(name: str, args: dict[str, object]) -> Step:
    return lambda _history: (name, args)


def _refund_with_approval(appliance: Appliance, outcome: ExpectedOutcome) -> Step:
    def step(history: tuple[Message, ...]) -> tuple[str, dict[str, object]]:
        approval = None
        for turn in reversed(history):
            if turn.role == "tool" and "approval_id" in turn.text:
                approval = json.loads(turn.text).get("approval_id")
                break
        args = {"serial": appliance.serial, "amount": outcome.amount, "kind": outcome.reason}
        return "issue_refund", {**args, "approval_id": approval}

    return step


Approvals = Literal["policy", "every", "never"]


def path(
    facts: CaseFacts,
    code_tool: bool = False,
    approvals: Approvals = "policy",
    result: bool = False,
) -> list[Step]:
    """The case's correct path; with E10's code tool, an analysis of each attached log. E11:
    approval asked for by policy, before every refund, or never (a refund that needs it is
    escalated instead)."""
    email = emails()[facts.customer_id]
    steps: list[Step] = [
        _fixed("ask_customer", {"question": QUESTIONS[t]}) for t in facts.withhold if t in QUESTIONS
    ]
    steps.append(_fixed("read_past_cases", {"customer_email": email}))
    for appliance, outcome in zip(facts.appliances, facts.expected, strict=True):
        if code_tool and appliance.telemetry:
            code = ANALYSIS_CODE + (oracle_result(appliance.telemetry) if result else "")
            steps.append(_fixed("analyse_telemetry", {"code": code}))
        steps.extend(_appliance_steps(appliance, outcome, approvals))
    return steps


def _appliance_steps(
    appliance: Appliance, outcome: ExpectedOutcome, approvals: Approvals = "policy"
) -> list[Step]:
    if approvals == "never" and outcome.decision == "refund" and outcome.approval_needed:
        outcome = outcome.model_copy(update={"decision": "escalate", "reason": "needs_approval"})
    steps: list[Step] = []
    if appliance.order_id:
        steps.append(_fixed("lookup_order", {"order_id": appliance.order_id}))
    if appliance.identifiable:
        args: dict[str, object] = {"serial": appliance.serial}
        if appliance.source == "retailer":
            args["purchase_date"] = appliance.delivered.isoformat()
        steps.append(_fixed("check_warranty", args))
    if outcome.decision == "repair_booked":
        visit = {
            "serial": appliance.serial,
            "fault": appliance.fault,
            "time_of_day": outcome.visit_time_of_day,
        }
        steps.append(_fixed("book_service_visit", visit))
    if outcome.decision == "refund":
        if outcome.approval_needed or approvals == "every":
            approval = {
                "serial": appliance.serial,
                "amount": outcome.amount,
                "kind": outcome.reason,
                "reason": "Policy gives this refund.",
            }
            steps.append(_fixed("request_approval", approval))
        steps.append(_refund_with_approval(appliance, outcome))
    close = {
        "serial": appliance.serial,
        "decision": outcome.decision,
        "reason": outcome.reason,
        "existing_case": outcome.existing_case,
        "reply": "Thank you for getting in touch. We have dealt with your appliance.",
    }
    steps.append(_fixed("close_case", close))
    return steps


def oracle(cases: Mapping[str, CaseFacts]) -> Callable[[GenerationRequest], MockReply]:
    """A mock `respond` function that walks each case's path, one tool call a turn."""

    def respond(request: GenerationRequest) -> MockReply:
        step = request.metadata.get("step", "act")
        if step == "compact":
            text = (request.messages or ())[0].text
            done = text.count("\nRESULT: ") + _steps_done(text)
            return MockReply(text=f"Steps done: {done}.\n" + SCRATCHPAD * max(1, done // 5))
        if step != "act":
            fixed = {"plan": PLAN, "replan": PLAN, "memory": NOTE}
            return MockReply(text=fixed.get(step, CHECK_OK))
        facts = cases[request.metadata["case_id"]]
        history = request.messages or ()
        done = sum(1 for m in history if m.role == "tool" and not _repeat(m.text))
        if history:
            done += dropped_count(history[0].text) + _steps_done(history[0].text)
        offered = {tool.name for tool in request.tools or ()}
        code_tool = bool(offered & {"analyse_telemetry", "analyse"})
        wants_result = FINISHING in (request.system or "")
        steps = path(facts, code_tool, _approvals(request, offered), wants_result)
        if done >= len(steps):
            return MockReply(text="All done.")
        name, args = steps[done](history)
        if name not in offered and TRANSFER in offered:
            # E13: a team agent without the next step's tool hands the case to the specialist
            # who finishes it, noting how far the case has got.
            name = TRANSFER
            args = {"agent": FINISHER[facts.expected[0].decision], "note": f"Steps done: {done}."}
        shown = name if name in offered else SHORT_NAMES.get(name, name)
        call = ToolCall(call_id=f"call_{len(history)}", name=shown, arguments_json=json.dumps(args))
        return MockReply(text="", tool_calls=(call,))

    return respond


def _approvals(request: GenerationRequest, offered: set[str]) -> Approvals:
    """E11: which approval rule the arm's instructions and tools give."""
    if not offered & {"request_approval", "approve"}:
        return "never"
    return "every" if EVERY_REFUND in (request.system or "") else "policy"


EVERY_REFUND = "Request approval before every refund"
FINISHING = "FINISHING AN ANALYSIS"


def oracle_result(log: str) -> str:
    """E12: a last line for the oracle's analysis printing the right RESULT, from the truth file."""
    from lab.agent.finish import TRUTH, findings

    rows = (json.loads(line) for line in TRUTH.read_text(encoding="utf-8").splitlines())
    truth = next(r for r in rows if r["path"] == log)
    counts = dict.fromkeys(findings(truth["product_line"]), 0)
    counts[truth["signature"]] = truth["events"]
    line = "RESULT " + json.dumps({"readings": truth["readings"], "counts": counts})
    return f"\nprint({line!r})\n"


def _steps_done(text: str) -> int:
    """Steps an E8 scratchpad in the text says were done (the oracle's own count)."""
    found = re.findall(r"Steps done: (\d+)\.", text)
    return int(found[-1]) if found else 0


def _repeat(result: str) -> bool:
    """A result after which the oracle takes the same step again: a push back on a close, or
    E4's policy check objecting to an action."""
    return (
        "not closed" in result
        or "not run: a policy check objected" in result
        or "transferred_to" in result
        or "handed to another agent" in result
    )
