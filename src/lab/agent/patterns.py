"""E4's agent patterns, around the reference loop in `lab.agent.loop`.

- **Plan and execute:** one call, with no tools, writes a numbered plan from the customer's
  message; the loop then works with the plan in its instructions. After the first tool error,
  one more call revises the plan from the transcript so far.
- **Reflect:** before each write action (a booking, a refund or a closing decision) runs, one
  call with no tools checks it against the policy. If the check objects, the action does not
  run and the objection goes back to the agent as the tool's result; the agent may revise or
  repeat it, and a repeat of the same action for the same appliance runs without a second check.

Each extra call is the same model and settings as the arm. Its transcript is text, so the extra
call needs no tool definitions.
"""

import json
from dataclasses import dataclass

from lab.agent.message_prompts import policy_text
from lab.agent.tool_specs import BY_NAME
from lab.providers.base import GenerationRequest, GenerationResult
from lab.providers.messages import Message, ToolCall, user

PLAN_TOKENS = 400
CHECK_TOKENS = 200
RESULT_CHARS = 600
WRITE_TOOLS = tuple(tool.name for tool in BY_NAME.values() if tool.writes)

PLANNER = """\
You plan the work for Halvard Home's warranty case agent, an invented appliance maker. Today is
{today}. Read the customer's message and write a short numbered plan: for each appliance, the
steps the agent should take with its tools (find the order, check cover, read past cases, ask
the customer for anything missing, apply the policy's rules in order, take the action the rule
gives, close the case). Name the tools by these names: {tools}. Write only the plan.

POLICY
{policy}
"""

REPLANNER = """\
You plan the work for Halvard Home's warranty case agent, an invented appliance maker. Today is
{today}. A step went wrong. Read the transcript so far and write a revised numbered plan for
what is left. Name the tools by these names: {tools}. Write only the plan.

POLICY
{policy}
"""

CHECKER = """\
You check one action by Halvard Home's warranty case agent, an invented appliance maker, before
it runs. Today is {today}. Read the policy, the transcript and the proposed action. Does the
action follow the policy for this appliance, including any approval it needs first? Answer with
JSON only: {{"ok": true}} or {{"ok": false, "problem": "<one sentence>"}}.

POLICY
{policy}
"""


@dataclass(frozen=True)
class Check:
    ok: bool
    problem: str


def transcript(history: list[Message]) -> str:
    """The conversation as text: the customer's message, each call and each result."""
    lines = []
    for message in history:
        if message.role == "user":
            photos = f" [{len(message.images)} photo(s) attached]" if message.images else ""
            lines.append(f"CUSTOMER OR SYSTEM: {message.text}{photos}")
        elif message.role == "assistant":
            if message.text.strip():
                lines.append(f"AGENT: {message.text.strip()}")
            lines += [f"AGENT CALLS {c.name}({c.arguments_json})" for c in message.tool_calls]
        else:
            lines.append(f"RESULT: {message.text[:RESULT_CHARS]}")
    return "\n".join(lines)


def _request(
    base: GenerationRequest, step: str, system: str, messages: tuple[Message, ...], tokens: int
) -> GenerationRequest:
    return base.model_copy(
        update={
            "metadata": {**base.metadata, "step": step},
            "system": system,
            "messages": messages,
            "tools": None,
            "tool_choice": None,
            "max_output_tokens": tokens,
        }
    )


def _fill(template: str, today: str, tools: str) -> str:
    return template.format(today=today, tools=tools, policy=policy_text())


def plan_request(
    base: GenerationRequest, first: Message, today: str, tools: str
) -> GenerationRequest:
    return _request(base, "plan", _fill(PLANNER, today, tools), (first,), PLAN_TOKENS)


def replan_request(
    base: GenerationRequest, history: list[Message], today: str, tools: str
) -> GenerationRequest:
    messages = (user(transcript(history)),)
    return _request(base, "replan", _fill(REPLANNER, today, tools), messages, PLAN_TOKENS)


def check_request(
    base: GenerationRequest, history: list[Message], call: ToolCall, today: str
) -> GenerationRequest:
    proposed = f"PROPOSED ACTION: {call.name}({call.arguments_json})"
    text = transcript(history) + "\n\n" + proposed
    return _request(base, "check", _fill(CHECKER, today, ""), (user(text),), CHECK_TOKENS)


def read_check(result: GenerationResult) -> Check:
    """The checker's verdict; anything unreadable counts as no objection."""
    text = result.text.strip()
    start, end = text.find("{"), text.rfind("}")
    try:
        verdict = json.loads(text[start : end + 1])
    except ValueError:
        return Check(ok=True, problem="")
    if not isinstance(verdict, dict) or verdict.get("ok", True) is not False:
        return Check(ok=True, problem="")
    return Check(ok=False, problem=str(verdict.get("problem") or "the action breaks the policy"))


def check_key(name: str, arguments_json: str) -> tuple[str, str]:
    """Each action is checked once per appliance: a repeat after an objection runs."""
    try:
        serial = str(json.loads(arguments_json).get("serial", ""))
    except (ValueError, AttributeError):
        serial = ""
    return name, serial


def objection(problem: str) -> dict[str, str]:
    return {
        "error": f"not run: a policy check objected: {problem} Change the action if the check "
        "is right; if you are sure it is right, call it again and it will run."
    }
