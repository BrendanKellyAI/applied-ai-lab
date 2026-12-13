"""E13: a triage agent handing the case to specialists, each with its own instructions and only
the tools for its job.

The case runs in one loop, as for a single agent; what changes at a handoff is who is acting:
the next request carries that agent's instructions and tools. With `shared` handoffs the next
agent reads the whole conversation so far (the default in most agent SDKs); with `brief` it reads
only the note the last agent wrote (a manager briefing a worker), so whatever the note leaves out
is lost to it. Every agent reads the same policy as the single agent, so the tools and the
handoffs are what differ.
"""

from collections.abc import Mapping
from typing import Literal

from lab.agent.env import CaseEnv
from lab.agent.message_prompts import policy_text
from lab.agent.tool_specs import TEAM_AGENTS
from lab.providers.messages import Message, user

TRANSFER = "transfer_to"
FIRST = "triage"
TeamMode = Literal["none", "shared", "brief"]

TOOLS: Mapping[str, tuple[str, ...]] = {
    "triage": ("lookup_order", "read_past_cases", "ask_customer", TRANSFER),
    "warranty": (
        "lookup_order",
        "check_warranty",
        "search_knowledge_base",
        "read_past_cases",
        "ask_customer",
        "close_case",
        TRANSFER,
    ),
    "service": (
        "lookup_order",
        "check_warranty",
        "ask_customer",
        "book_service_visit",
        "close_case",
        TRANSFER,
    ),
    "refunds": (
        "lookup_order",
        "check_warranty",
        "ask_customer",
        "request_approval",
        "issue_refund",
        "close_case",
        TRANSFER,
    ),
}

DUTIES: Mapping[str, str] = {
    "triage": (
        "Read each new case: identify the customer's appliance and what they want, read their "
        "past cases, and transfer the case to the agent who can finish it. You cannot check "
        "cover, act or close a case yourself."
    ),
    "warranty": (
        "Check the appliance's cover and apply the policy's rules in order. Close the case "
        "yourself when the decision is a decline, a replacement, an escalation or an existing "
        "case. Transfer to service for a repair visit, and to refunds for a refund."
    ),
    "service": (
        "Book repair visits: check the appliance is in cover, book a visit for the fault, at a "
        "time that suits the customer, and close the case as repair_booked. Transfer to another "
        "agent if the case needs something else."
    ),
    "refunds": (
        "Issue refunds: work out the refund the policy gives, request approval where the policy "
        "needs it, issue the refund and close the case as refund. Transfer to another agent if "
        "the case needs something else."
    ),
}

PROMPT = """\
You are the {agent} agent in the warranty team of Halvard Home, an invented appliance maker.
Today is {today}.

The team: triage reads each new case and routes it; warranty decides cover and closes declines,
replacements, escalations and existing cases; service books repair visits; refunds issues
refunds, with approval where the policy needs it. Each agent has only the tools for its job.
When the case needs a step you cannot take, hand it on with transfer_to and a note of everything
the next agent needs. When another agent has handed the case to you, it is yours: carry on from
where they left off with your tools. Speak to the customer only through ask_customer and
close_case.

YOUR JOB
{duty}

Follow the policy below exactly. Close each appliance once with close_case, after any booking or
refund, with the decision, the reason code and a short reply to the customer. Ask the customer
only for details you cannot find with your tools.

POLICY
{policy}
"""

# Which specialist finishes a case with each expected decision (for the oracle and the analysis
# of where triage sent a case first).
FINISHER = {
    "repair_booked": "service",
    "refund": "refunds",
    "decline": "warranty",
    "replacement": "warranty",
    "escalate": "warranty",
    "existing_case": "warranty",
}


def systems(env: CaseEnv) -> dict[str, str]:
    """Each agent's instructions."""
    today, policy = env.policy.as_of.isoformat(), policy_text()
    return {
        agent: PROMPT.format(agent=agent, today=today, duty=DUTIES[agent], policy=policy)
        for agent in TEAM_AGENTS
    }


def transfer(current: str, args: Mapping[str, object]) -> tuple[str | None, dict[str, object]]:
    """The agent a transfer hands to, or None if it is refused, and the tool's result."""
    target, note = str(args.get("agent", "")), str(args.get("note", "")).strip()
    if target not in TEAM_AGENTS:
        return None, {"error": f"there is no agent called {target}"}
    if target == current:
        return None, {"error": f"you are the {current} agent; carry on with the case"}
    if not note:
        return None, {"error": "write a note for the next agent"}
    return target, {"transferred_to": target, "next": HANDED_ON.format(agent=target)}


HANDED_ON = "You are now the {agent} agent and the case is yours: carry on with your tools."


NOT_RUN = {"error": "not run: the case was handed to another agent"}


def brief(sender: str, note: str, header: str) -> Message:
    """What the next agent reads in a brief handoff: the case's sender line and the note."""
    return user(f"{header}\n\nCase handed to you by the {sender} agent:\n{note}")


def header(first: Message) -> str:
    """The customer's From line, which a ticket carries whoever holds it."""
    return first.text.splitlines()[0]
