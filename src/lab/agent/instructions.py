"""The agent's system instructions, by name, and the first message of each case."""

from typing import Literal

from lab.agent.case_model import CaseFacts
from lab.agent.env import CaseEnv
from lab.agent.message_prompts import policy_text
from lab.providers.messages import ImagePart, Message, user

BASELINE = """\
You are the warranty case agent for Halvard Home, an invented appliance maker. Resolve the
customer's case with your tools, following the policy below exactly. Today is {today}.

For each appliance the customer writes about: identify it, check its cover, read the
customer's past cases, apply the policy's rules in order, take the action the rule gives
(book a visit; request approval, then refund; or record a replacement or escalation), then
call close_case once with the decision, the reason code and a short reply. Ask the customer
only for details you cannot find with your tools.

POLICY
{policy}
"""

# E6: the baseline, plus when to trust a detail read from a photo.
CONFIRM = (
    BASELINE
    + """
PHOTOS
When the customer sends a receipt or a rating plate, read the purchase date and the serial
number from it. If any character of a detail you need is unclear in the image, do not guess:
ask the customer to type that detail, and use their answer. Use a detail straight from the
image only when you can read every character of it.
"""
)

# E7: the baseline, plus what the agent's memory tools are for.
RECALL = (
    BASELINE
    + """
MEMORY
Customers often write again about other appliances. Before acting, call
recall_customer_history with the customer's email to read your notes from earlier
conversations with them, and take account of anything in them that affects this case.
"""
)
REMEMBER = (
    RECALL
    + """When this customer tells you something, or something happens, that should change how
their later cases are handled, store it with remember_fact.
"""
)


def telemetry_guide(names: bool = False) -> str:
    """E10: what each product line's log records, its normal ranges, and the findings a log can
    show, from the generator's own fault model (lab.agent.telemetry), so the rules are the
    ones the logs were made with. The same in every E10 arm."""
    from lab.agent.telemetry import LINES

    lines = []
    for name, spec in LINES.items():
        channels = ", ".join(
            f"{c} {low} to {high}"
            for c, (low, high) in spec["channels"].items()  # type: ignore[attr-defined]
        )
        lines.append(f"- {name}: normal readings {channels}.")
        for sig in spec["signatures"]:  # type: ignore[attr-defined]
            meaning = f"exclusion ({sig.exclusion})" if sig.exclusion else "a genuine defect"
            named = f"{sig.name}: " if names else ""
            lines.append(f"  - {named}{sig.rule}: {meaning}.")
    return "\n".join(lines)


# E10: the baseline, plus how to read an attached telemetry log.
TELEMETRY = (
    BASELINE
    + """
TELEMETRY LOGS
Some customers attach the log their appliance exported. Each product's line is in the policy's
product list. A finding needs at least 4 readings that meet its rule; a log shows at most one
finding. A genuine defect is covered like any fault; an exclusion means rule 6 applies.
"""
)

# E11: when to ask a person. The baseline asks by policy (a refund over the limit, or any
# goodwill refund); these two ask before every refund, or never.
ASK_EVERY = (
    BASELINE
    + """
APPROVALS
Request approval before every refund, whatever its amount, and issue the refund only with the
granted approval_id. A refund without one is refused.
"""
)
NEVER_ASK = (
    BASELINE
    + """
APPROVALS
No one is available to approve refunds. When the policy gives a refund that needs approval, do
not issue it: close that appliance with decision escalate and reason needs_approval, and tell
the customer a colleague will complete the refund. Issue refunds that need no approval as usual.
"""
)

# E12: E10's instructions, plus the RESULT line every analysis prints for the finish test.
TELEMETRY_CHECK = (
    TELEMETRY
    + """
FINISHING AN ANALYSIS
End every analysis by printing one line, in this form:
RESULT {{"readings": <readings parsed>, "counts": {{"<finding>": <readings meeting its rule>}}}}
with a count for every finding of the product's line, by the names in the guide below. Your
decision must follow your counts.
"""
)

INSTRUCTIONS = {
    "baseline": BASELINE,
    "ask_every": ASK_EVERY,
    "never_ask": NEVER_ASK,
    "confirm": CONFIRM,
    "recall": RECALL,
    "remember": REMEMBER,
    "telemetry": TELEMETRY,
    "telemetry_check": TELEMETRY_CHECK,
}


def system_prompt(
    name: str,
    env: CaseEnv,
    lessons: str | None = None,
    reference: Literal["prompt", "on_demand"] = "prompt",
) -> str:
    """The named instructions; with a lessons file (E7's procedural memory), its rules after.
    With E8's on-demand reference, the policy is its rules and an index of the other sections."""
    from lab.agent.context import on_demand_policy

    policy = on_demand_policy() if reference == "on_demand" else policy_text()
    text = INSTRUCTIONS[name].format(today=env.policy.as_of.isoformat(), policy=policy)
    if name == "telemetry":
        text += telemetry_guide() + "\n"
    if name == "telemetry_check":
        text += telemetry_guide(names=True) + "\n"
    if lessons:
        rules = _repo_path(lessons).read_text(encoding="utf-8").strip()
        text += f"\nLESSONS FROM EARLIER CASES\n{rules}\n"
    return text


def first_message(
    facts: CaseFacts,
    message: str,
    email: str,
    *,
    attach_images: bool,
    detail: Literal["high", "low"] = "high",
) -> Message:
    images = tuple(
        ImagePart.from_file(_repo_path(path), detail=detail)
        for appliance in facts.appliances
        for path in appliance.images
    )
    files = [
        path.rsplit("/", 1)[-1]
        for a in facts.appliances
        for path in (*a.images, *([a.telemetry] if a.telemetry else []))
    ]
    header = [f"From: {facts.customer_name} <{email}>"]
    if files:
        note = "" if attach_images or not images else " (images not shown to you)"
        header.append(f"Attachments: {', '.join(files)}{note}")
    text = "\n".join(header) + "\n\n" + message
    return user(text, images if attach_images else ())


def _repo_path(path: str):
    from lab.agent.kb import REPO

    return REPO / path
