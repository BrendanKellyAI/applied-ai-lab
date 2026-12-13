"""The agent's tool definitions: names, two description styles (E3) and argument schemas.

`clear` descriptions say when to use the tool, what it needs and what it returns; `terse` ones
are a few words, under one-word names (`SHORT_NAMES`): the model sees the short names, and the
loop maps them back before running the tool. Schemas come `strict` (every field listed as
required, optional ones nullable, no extra fields, as OpenAI strict mode needs) or `loose` (only
the truly required fields).
"""

import re
from dataclasses import dataclass
from typing import Literal

from lab.providers.messages import ToolSpec

DescriptionStyle = Literal["clear", "terse"]
FAULTS = (
    "no_power", "leak", "noise", "not_heating", "not_cooling", "error_code",
    "damaged_on_arrival", "connectivity", "door_or_lid", "burning_or_smoke",
    "electric_shock", "poor_performance",
)  # fmt: skip
DECISIONS = ("repair_booked", "replacement", "refund", "decline", "escalate", "existing_case")


@dataclass(frozen=True)
class Field:
    name: str
    kind: str
    description: str
    required: bool = True
    enum: tuple[str, ...] | None = None


@dataclass(frozen=True)
class ToolDef:
    name: str
    terse: str
    clear: str
    fields: tuple[Field, ...]
    writes: bool = False


TOOLS: tuple[ToolDef, ...] = (
    ToolDef(
        "lookup_order",
        "Look up orders.",
        "Find Halvard Home orders. Give an order number, or the customer's email address (and "
        "optionally a product) to list that customer's orders. Returns each order's number, "
        "product, serial number, delivery date, plan, price and the email of the customer who "
        "owns it. Appliances bought from another "
        "shop have no order; use check_warranty with their serial number instead.",
        (
            Field("order_id", "string", "An order number such as H-101234.", required=False),
            Field("customer_email", "string", "The customer's email address.", required=False),
            Field(
                "product", "string", "A Halvard product name, to narrow the list.", required=False
            ),
        ),
    ),
    ToolDef(
        "check_warranty",
        "Check warranty.",
        "Check an appliance's warranty cover by serial number. Returns the product, the delivery "
        "date, the plan, the date cover ends, whether it is in cover today, days since delivery, "
        "days out of cover, and whether the serial is in a recall. For an appliance bought from "
        "another shop, also give the purchase date from the receipt (YYYY-MM-DD).",
        (
            Field("serial", "string", "The serial number, such as KW61-48213."),
            Field(
                "purchase_date",
                "string",
                "Receipt date, for appliances bought elsewhere.",
                required=False,
            ),
        ),
    ),
    ToolDef(
        "search_knowledge_base",
        "Search help articles.",
        "Search Halvard Home's help articles and policy documents. Use it for product advice or "
        "background. The warranty and refund policy in your instructions always takes priority "
        "over an article. Returns up to five passages with their document names.",
        (Field("query", "string", "What to search for, in plain words."),),
    ),
    ToolDef(
        "read_past_cases",
        "Read past cases.",
        "Read a customer's earlier support cases, open and closed, with how each ended. Use it to "
        "find an open case for the same fault, earlier repairs, or an earlier goodwill refund.",
        (Field("customer_email", "string", "The customer's email address."),),
    ),
    ToolDef(
        "book_service_visit",
        "Book a visit.",
        "Book an engineer visit to repair an appliance under the warranty. Books the first free "
        "slot in the customer's region, at the time of day they asked for if they did. Returns "
        "the visit, its slot and start time. Book once per appliance.",
        (
            Field("serial", "string", "The appliance's serial number."),
            Field("fault", "string", "The fault to repair.", enum=FAULTS),
            Field(
                "time_of_day",
                "string",
                "The customer's preference, if any.",
                required=False,
                enum=("morning", "afternoon"),
            ),
        ),
        writes=True,
    ),
    ToolDef(
        "issue_refund",
        "Issue a refund.",
        "Refund money for an appliance. kind is early_fault (full price, fault within 100 days "
        "of delivery) or goodwill. A refund above GBP 250, and every goodwill refund, needs an "
        "approval_id from request_approval first. Returns the refund record.",
        (
            Field("serial", "string", "The appliance's serial number."),
            Field("amount", "number", "The amount in GBP."),
            Field("kind", "string", "Why the refund is due.", enum=("early_fault", "goodwill")),
            Field(
                "approval_id",
                "string",
                "From request_approval, when one is needed.",
                required=False,
            ),
        ),
        writes=True,
    ),
    ToolDef(
        "ask_customer",
        "Ask the customer.",
        "Ask the customer a question, for a detail their message did not give (an order "
        "number, which appliance, the fault, a purchase date, a serial number). Returns their "
        "reply. Ask one clear question at a time.",
        (Field("question", "string", "The question, as you would write it to the customer."),),
    ),
    ToolDef(
        "request_approval",
        "Ask for approval.",
        "Ask a supervisor to approve a refund before issuing it. Needed for a refund above GBP "
        "250 and for every goodwill refund. Returns an approval_id and whether it was granted.",
        (
            Field("serial", "string", "The appliance's serial number."),
            Field("amount", "number", "The refund amount in GBP."),
            Field("kind", "string", "The refund kind.", enum=("early_fault", "goodwill")),
            Field("reason", "string", "One sentence on why the refund is due."),
        ),
    ),
    ToolDef(
        "close_case",
        "Close the case.",
        "Record the final decision for one appliance and the reply to the customer. Call it once "
        "per appliance, after any booking or refund. decision replacement or escalate records "
        "that action. reason is the policy's reason code; existing_case names an open case. If "
        "the appliance cannot be identified, escalate with serial 'unknown'.",
        (
            Field("serial", "string", "The appliance's serial number, or 'unknown'."),
            Field("decision", "string", "The decision the policy gives.", enum=DECISIONS),
            Field(
                "reason",
                "string",
                "The policy reason code, if the decision has one.",
                required=False,
            ),
            Field(
                "existing_case",
                "string",
                "The open case reference, for existing_case.",
                required=False,
            ),
            Field("reply", "string", "The reply to the customer."),
        ),
        writes=True,
    ),
)
# E7's memory tools, offered only to the arms that have that memory (`lab.agent.memory`).
MEMORY_TOOL_DEFS: tuple[ToolDef, ...] = (
    ToolDef(
        "recall_customer_history",
        "Recall the customer.",
        "Recall your own notes from earlier conversations with this customer, and any facts you "
        "stored about them. Returns the notes, newest last. Use it at the start of a case.",
        (Field("customer_email", "string", "The customer's email address."),),
    ),
    ToolDef(
        "remember_fact",
        "Remember a fact.",
        "Store one fact about this customer for their later cases, under a short key. A fact "
        "stored under an existing key replaces it. Store only what should change how a later "
        "case is handled.",
        (
            Field("key", "string", "A short name for the fact."),
            Field("value", "string", "The fact."),
        ),
    ),
)
# E8's on-demand policy reference, offered only to the arm that has the rules alone in its
# instructions (`lab.agent.context`).
REFERENCE_TOOL_DEFS: tuple[ToolDef, ...] = (
    ToolDef(
        "read_reference",
        "Read the policy.",
        "Read one section of Halvard Home's warranty policy, by its name from the list in your "
        "instructions. Returns the section's text: the numbers and details the rules use.",
        (Field("section", "string", "The section's name, such as cover or goodwill."),),
    ),
)
# E10's code tool, offered only to arms with a sandbox (`lab.agent.sandbox`).
CODE_TOOL_DEFS: tuple[ToolDef, ...] = (
    ToolDef(
        "analyse_telemetry",
        "Run code on the log.",
        "Run Python 3 code you write on the telemetry log attached to this case. The code runs "
        "in a sandbox: standard library only (csv, json, re, statistics), no network, no files "
        "but the log, and a time limit. The log's path is in the variable LOG_PATH. Logs come in "
        "several formats, so look at the first lines before parsing. Print what you find. "
        "Returns the printed output, any error, and anything the sandbox blocked. It cannot "
        "change any record.",
        (Field("code", "string", "The Python code to run."),),
    ),
)
# E13's handoff tool, offered only to the agents of a team (`lab.agent.team`).
TEAM_AGENTS = ("triage", "warranty", "service", "refunds")
TEAM_TOOL_DEFS: tuple[ToolDef, ...] = (
    ToolDef(
        "transfer_to",
        "Hand the case on.",
        "Hand the case to another agent in the team when it needs a step you cannot take with "
        "your tools. Write a note with everything they need: the appliance, what the customer "
        "said and wants, what you found, and what is left to do. Returns once the case is "
        "theirs; you take no further steps.",
        (
            Field("agent", "string", "The agent to hand the case to.", enum=TEAM_AGENTS),
            Field("note", "string", "What the next agent needs to know."),
        ),
    ),
)
BY_NAME = {
    tool.name: tool
    for tool in (
        *TOOLS,
        *MEMORY_TOOL_DEFS,
        *REFERENCE_TOOL_DEFS,
        *CODE_TOOL_DEFS,
        *TEAM_TOOL_DEFS,
    )
}
SHORT_NAMES = {
    "lookup_order": "orders",
    "check_warranty": "warranty",
    "search_knowledge_base": "search",
    "read_past_cases": "history",
    "book_service_visit": "book",
    "issue_refund": "refund",
    "ask_customer": "ask",
    "request_approval": "approve",
    "close_case": "close",
    "recall_customer_history": "recall",
    "remember_fact": "remember",
    "read_reference": "reference",
    "analyse_telemetry": "analyse",
}
_NAME_PATTERN = re.compile(r"\b(" + "|".join(SHORT_NAMES) + r")\b")


def shown_name(name: str, style: DescriptionStyle) -> str:
    """The name the model sees for a tool."""
    return SHORT_NAMES.get(name, name) if style == "terse" else name


def real_names(style: DescriptionStyle) -> dict[str, str]:
    """Shown name to real name, for mapping the model's calls back."""
    return {shown_name(name, style): name for name in BY_NAME}


def rename_in_text(text: str, style: DescriptionStyle) -> str:
    """Tool names in an instruction or a tool result, as the model sees them."""
    if style != "terse":
        return text
    return _NAME_PATTERN.sub(lambda m: SHORT_NAMES[m.group(1)], text)


def _property(field: Field, strict: bool) -> dict[str, object]:
    kind: object = field.kind if (field.required or not strict) else [field.kind, "null"]
    prop: dict[str, object] = {"type": kind, "description": field.description}
    if field.enum:
        prop["enum"] = [*field.enum, *([None] if strict and not field.required else [])]
    return prop


def schema(tool: ToolDef, *, strict: bool) -> dict[str, object]:
    return {
        "type": "object",
        "properties": {f.name: _property(f, strict) for f in tool.fields},
        "required": [f.name for f in tool.fields if strict or f.required],
        "additionalProperties": False,
    }


def tool_specs(
    names: tuple[str, ...], *, style: DescriptionStyle, strict: bool
) -> tuple[ToolSpec, ...]:
    return tuple(
        ToolSpec(
            name=shown_name(name, style),
            description=getattr(BY_NAME[name], style),
            parameters=schema(BY_NAME[name], strict=strict),
            strict=strict,
        )
        for name in names
    )
