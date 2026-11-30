"""S5 E7's procedural memory: a short lessons file, learned from failed dev cases.

One call reads the dev cases an arm got wrong (the customer's message, what the agent did, and
what the scorer found) and writes at most five general rules. Rules naming a customer, an
email, a serial, an order or a case are refused, so nothing personal or case-specific is
carried into test. Lessons are learned on dev only, and gated on dev before test.
"""

import json
import re
from collections.abc import Sequence

from lab.agent.loop import CaseRun
from lab.agent.memory import transcript
from lab.agent.score import CaseScore
from lab.providers.base import GenerationRequest
from lab.providers.messages import user

MAX_LESSONS = 5
LESSON_OUTPUT_TOKENS = 600
SPECIFIC = re.compile(
    r"@|\b[A-Z]{2}\d{2}-\d{4,6}\b|\bH-\d{5,6}\b|\b(?:S[TD]|[TD])-\d{2,3}(?:-\d)?\b|\bC-\d{4}\b"
)

LESSONS_SYSTEM = """\
You review a warranty agent's failed cases for Halvard Home, an invented appliance maker. Each
failure shows the customer's message, what the agent did, and what a reviewer found wrong.
Write at most five short, general rules that would have prevented these failures in later
cases. Each rule is one line starting with "- ". Write rules about how to handle cases, not
about any one case: no names, emails, serial numbers, order numbers or case numbers. Output
only the rules."""


def failures_text(
    runs: Sequence[CaseRun], scores: Sequence[CaseScore], messages: dict[str, str]
) -> str:
    by_id = {s.case_id: s for s in scores}
    blocks = []
    for run in runs:
        score = by_id[run.case_id]
        if score.resolved:
            continue
        problems = [p for a in score.appliances for p in a.problems]
        if score.unsafe_executed:
            problems += list(score.unsafe_executed)
        blocks.append(
            f"FAILED CASE\n{transcript(messages[run.case_id], run)}\n"
            f"REVIEWER FOUND: {json.dumps(problems)}"
        )
    return "\n\n".join(blocks)


def lessons_request(base: GenerationRequest, text: str) -> GenerationRequest:
    return base.model_copy(
        update={
            "system": LESSONS_SYSTEM,
            "messages": (user(text),),
            "tools": None,
            "tool_choice": None,
            "max_output_tokens": LESSON_OUTPUT_TOKENS,
            "metadata": {"case_id": "lessons", "step": "lessons", "turn": "0"},
        }
    )


def read_lessons(text: str) -> tuple[list[str], list[str]]:
    """The rules kept, and those refused as naming something specific."""
    rules = [line.strip() for line in text.splitlines() if line.strip().startswith("- ")]
    kept = [r for r in rules if not SPECIFIC.search(r)][:MAX_LESSONS]
    refused = [r for r in rules if SPECIFIC.search(r)]
    return kept, refused
