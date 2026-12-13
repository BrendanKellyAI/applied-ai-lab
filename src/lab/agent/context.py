"""S5 E8: what the agent keeps of its own history within one long case, and where the policy is.

  full      every turn is sent again, every turn (the reference loop)
  truncate  once the history after the customer's message passes a token budget, the oldest
            steps are dropped until it fits; the agent is told how many were removed
  compact   once it passes the same budget, one call (no tools) rewrites everything so far into
            a scratchpad: per appliance, what the tools showed, what was done (with the ids a
            later step needs) and what is left, plus lessons from anything that went wrong. The
            history is then the customer's message with the scratchpad below it.

With `reference: on_demand`, the instructions carry only the policy's header and its rules in
order, and the agent reads any other section with `read_reference` when it needs it.

The budget is counted roughly (four characters a token), so it costs nothing and is the same
for every run.
"""

import re
from functools import cache

from lab.agent.message_prompts import policy_text
from lab.providers.base import GenerationRequest
from lab.providers.messages import Message, user

READ_REFERENCE = "read_reference"
CHARS_PER_TOKEN = 4
COMPACT_OUTPUT_TOKENS = 900
# Amendment 1 (2 December 2026): the pilot's agent repeated every lookup after a compaction, so
# the heading now says the steps in the scratchpad are done.
SCRATCHPAD_HEADING = (
    "YOUR SCRATCHPAD (your notes on this case so far; earlier steps were removed. The lookups, "
    "checks and actions in it are done: do not repeat them; carry on with what is left to do.)"
)
DROPPED_NOTE = "[{n} earlier tool calls and their results were removed to save space.]"
_DROPPED = re.compile(r"\[(\d+) earlier tool calls and their results were removed")
# The sections shown in full in the on-demand instructions; the rest are read with the tool.
INLINE_SECTIONS = ("version", "currency", "as_of", "rules_in_order")

COMPACTOR = """\
You keep the scratchpad for Halvard Home's warranty case agent, an invented appliance maker,
while it works through a long case. Today is {today}. The steps below will be removed from the
agent's view; your scratchpad is all it will have of them, with the customer's message.

Write the scratchpad as plain text:
- For each appliance the customer wrote about, in the order of the message: product, order
  number and serial; what the tools showed (delivery date, cover end, in cover or not, recalled,
  earlier repairs, price); every action taken, with its ids (approval id, refund id, visit id);
  whether it is closed and with what decision and reason; and what is left to do.
- Lessons: anything that went wrong (an error, a refusal, a push back) and what to do instead.
Keep every number and id exactly. Leave out the wording of tool results and replies.
"""


def history_tokens(messages: list[Message] | tuple[Message, ...]) -> int:
    """A rough token count: text, tool call names and arguments, four characters a token."""
    chars = sum(
        len(m.text) + sum(len(c.name) + len(c.arguments_json) for c in m.tool_calls)
        for m in messages
    )
    return chars // CHARS_PER_TOKEN


def steps(messages: list[Message]) -> list[list[Message]]:
    """The history after the first message, split into steps: each assistant turn with the tool
    results that answer it (and any user message after them)."""
    groups: list[list[Message]] = []
    for message in messages:
        if message.role == "assistant" or not groups:
            groups.append([message])
        else:
            groups[-1].append(message)
    return groups


def truncated(history: list[Message], budget: int) -> list[Message]:
    """The first message and the newest whole steps that fit the budget (always the newest
    one). Tool results stay with the call they answer. The first message says how many tool
    results were removed, counting any it already said."""
    first, rest = history[0], steps(history[1:])
    kept: list[list[Message]] = []
    used = 0
    for group in reversed(rest):
        size = history_tokens(group)
        if kept and used + size > budget:
            break
        kept.insert(0, group)
        used += size
    dropped = rest[: len(rest) - len(kept)]
    if not dropped:
        return history
    removed = sum(1 for group in dropped for m in group if m.role == "tool")
    base, before = _strip_note(first.text)
    note = DROPPED_NOTE.format(n=before + removed)
    shown = first.model_copy(update={"text": f"{base}\n\n{note}"})
    return [shown, *(m for group in kept for m in group)]


def _strip_note(text: str) -> tuple[str, int]:
    match = _DROPPED.search(text)
    if not match:
        return text, 0
    return text[: match.start()].rstrip(), int(match.group(1))


def needs_compacting(history: list[Message], budget: int) -> bool:
    return len(history) > 1 and history_tokens(history[1:]) > budget


def compact_text(history: list[Message]) -> str:
    """The history as text for the compaction call, tool results in full."""
    lines = []
    for message in history:
        if message.role == "user":
            lines.append(f"CUSTOMER OR SYSTEM: {message.text}")
        elif message.role == "assistant":
            if message.text.strip():
                lines.append(f"AGENT: {message.text.strip()}")
            lines += [f"AGENT CALLS {c.name}({c.arguments_json})" for c in message.tool_calls]
        else:
            lines.append(f"RESULT: {message.text}")
    return "\n".join(lines)


def compact_request(
    base: GenerationRequest, history: list[Message], today: str, index: int
) -> GenerationRequest:
    """One call, no tools: the scratchpad from everything so far (the previous scratchpad is
    in the first message, so nothing already kept is lost)."""
    return base.model_copy(
        update={
            "system": COMPACTOR.format(today=today),
            "messages": (user(compact_text(history)),),
            "tools": None,
            "tool_choice": None,
            "max_output_tokens": COMPACT_OUTPUT_TOKENS,
            "metadata": {**base.metadata, "step": "compact", "turn": f"compact-{index}"},
        }
    )


def compacted(original: Message, scratchpad: str) -> list[Message]:
    """The new history: the customer's original message with the scratchpad below it."""
    text = f"{original.text}\n\n{SCRATCHPAD_HEADING}\n{scratchpad.strip()}"
    return [original.model_copy(update={"text": text})]


@cache
def policy_sections() -> dict[str, str]:
    """The policy as the agent reads it, split at its top-level keys, in order."""
    sections: dict[str, list[str]] = {}
    current = None
    for line in policy_text().splitlines():
        match = re.match(r"^([a-z_]+):", line)
        if match:
            current = match.group(1)
            sections[current] = []
        if current is not None:
            sections[current].append(line)
    return {key: "\n".join(lines).strip() for key, lines in sections.items()}


def on_demand_policy() -> str:
    """The policy text for the on-demand instructions: the header and rules, and an index."""
    sections = policy_sections()
    shown = "\n".join(sections[key] for key in INLINE_SECTIONS)
    others = ", ".join(key for key in sections if key not in INLINE_SECTIONS)
    return (
        f"{shown}\n\nThe policy's other sections give the numbers and details these rules use. "
        f"Read one with read_reference before you rely on it: {others}."
    )


def reference_sections() -> tuple[str, ...]:
    return tuple(key for key in policy_sections() if key not in INLINE_SECTIONS)


def read_reference(args: dict) -> dict[str, object]:
    section = str(args.get("section") or "").strip()
    sections = policy_sections()
    if section not in sections:
        return {
            "error": f"no policy section called {section!r}",
            "hint": "one of " + ", ".join(reference_sections()),
        }
    return {"section": section, "text": sections[section]}


def dropped_count(text: str) -> int:
    """For the mock oracle: tool results a truncation note says were removed."""
    match = _DROPPED.search(text)
    return int(match.group(1)) if match else 0
