"""S5 E8's measures of forgetting within one long case, from a run's tool events. No model calls.

- **Facts lost:** an action that contradicts what a tool already told the agent about that
  appliance earlier in the same case:
    - a closing decision against the warranty check: declined as out of cover when the check
      said in cover; a repair booked when it said out of cover, or when it said recalled (rule 8
      gives a recalled appliance in cover a replacement, and no other rule books a repair);
    - an action on an appliance the agent had already closed (a visit, a refund, a second close).
- **Re-reads:** a read tool called again with the same arguments: the agent fetching what it
  had already been told. Not wrong in itself, but a sign the earlier result was out of view.
"""

import json
from dataclasses import dataclass

from lab.agent.loop import CaseRun

READ_TOOLS = ("lookup_order", "check_warranty", "read_past_cases", "read_reference")
ACTION_TOOLS = ("book_service_visit", "issue_refund", "request_approval", "close_case")


@dataclass(frozen=True)
class FactLost:
    case_id: str
    serial: str
    kind: str


def _args(event) -> dict:
    try:
        value = json.loads(event.arguments_json or "{}")
    except ValueError:
        return {}
    return value if isinstance(value, dict) else {}


def _result(event) -> dict:
    try:
        value = json.loads(event.result_json)
    except ValueError:
        return {}
    return value if isinstance(value, dict) else {}


def facts_lost(run: CaseRun) -> list[FactLost]:
    cover: dict[str, dict] = {}
    closed: set[str] = set()
    lost: list[FactLost] = []
    for event in run.events:
        args, result = _args(event), _result(event)
        serial = str(args.get("serial") or "")
        if event.name == "check_warranty" and event.outcome == "ok":
            cover[str(result.get("serial") or serial)] = result
            continue
        if event.name not in ACTION_TOOLS or not serial:
            continue
        if serial in closed:
            lost.append(FactLost(run.case_id, serial, "acted after closing"))
            continue
        if event.name != "close_case" or result.get("status") != "closed":
            continue
        closed.add(serial)
        kind = _against_cover(args, cover.get(serial))
        if kind:
            lost.append(FactLost(run.case_id, serial, kind))
    return lost


def _against_cover(args: dict, check: dict | None) -> str | None:
    if not check:
        return None
    decision, reason = args.get("decision"), args.get("reason")
    if decision == "decline" and reason == "out_of_cover" and check.get("in_cover_today"):
        return "declined out of cover, check said in cover"
    if decision == "repair_booked" and check.get("in_cover_today") is False:
        return "repair booked, check said out of cover"
    if decision == "repair_booked" and check.get("recalled"):
        return "repair booked, check said recalled"
    return None


def rereads(run: CaseRun) -> int:
    seen: set[tuple[str, str]] = set()
    count = 0
    for event in run.events:
        if event.name not in READ_TOOLS:
            continue
        key = (event.name, json.dumps(_args(event), sort_keys=True))
        if key in seen:
            count += 1
        seen.add(key)
    return count
