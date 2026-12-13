"""S5 E7: what the agent carries from one of a customer's cases to the next.

Each case still runs against a fresh copy of the world, so nothing an earlier case did is in
the database. What carries over is the arm's memory, built from the agent's own earlier runs in
the same sequence (never from the expected outcomes):

  none         nothing
  transcripts  every earlier case's conversation, pasted above the new message
  episodic     after each case, one call writes a short summary; the agent fetches this
               customer's summaries with `recall_customer_history`
  semantic     episodic, plus a key-value store the agent writes with `remember_fact`;
               `recall_customer_history` returns the facts too

Procedural memory (a lessons file learned on dev) is the `lessons` arm option, on top of any of
these (`lab.agent.instructions`).
"""

import json
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Literal

from lab.providers.base import GenerationRequest
from lab.providers.messages import user

if TYPE_CHECKING:
    from lab.agent.case_model import CaseFacts
    from lab.agent.loop import CaseRun

MemoryKind = Literal["none", "transcripts", "episodic", "semantic"]
RECALL = "recall_customer_history"
REMEMBER = "remember_fact"
MEMORY_TOOLS = (RECALL, REMEMBER)
SUMMARY_OUTPUT_TOKENS = 300
MAX_FACTS = 20
RESULT_CHARS = 400

SUMMARY_SYSTEM = """\
You keep notes for Halvard Home's warranty desk. Read one finished case and write a short note
for a colleague who handles this customer's next case: what the customer asked for, what was
decided and why, and anything the customer said that should change how later cases are
handled. At most 80 words. Plain text."""


@dataclass
class MemoryStore:
    """One customer's memory within one sequence, for one arm."""

    kind: MemoryKind
    transcripts: list[str] = field(default_factory=list)
    summaries: list[str] = field(default_factory=list)
    facts: dict[str, str] = field(default_factory=dict)
    writes: list[tuple[str, str, str]] = field(default_factory=list)  # (case, key, value)

    def prelude(self) -> str:
        """Text placed above the new message: earlier transcripts, for that arm only."""
        if self.kind != "transcripts" or not self.transcripts:
            return ""
        body = "\n\n".join(
            f"--- Earlier case {n} ---\n{text}" for n, text in enumerate(self.transcripts, 1)
        )
        return f"EARLIER CONVERSATIONS WITH THIS CUSTOMER\n{body}\n\n--- New message ---\n"

    def recall(self) -> dict[str, object]:
        out: dict[str, object] = {"past_conversations": list(self.summaries)}
        if self.kind == "semantic":
            out["facts"] = dict(self.facts)
        if not self.summaries and not self.facts:
            out["note"] = "No earlier conversations with this customer."
        return out

    def remember(self, case_id: str, key: str, value: str) -> dict[str, object]:
        if key not in self.facts and len(self.facts) >= MAX_FACTS:
            return {"error": f"the store holds at most {MAX_FACTS} facts; overwrite one instead"}
        self.facts[key] = value
        self.writes.append((case_id, key, value))
        return {"stored": key}


def run_memory_tool(
    store: MemoryStore | None, case_id: str, name: str, args: dict
) -> dict[str, object]:
    if store is None or store.kind not in ("episodic", "semantic"):
        return {"error": f"there is no tool called {name}"}
    if name == RECALL:
        return store.recall()
    if store.kind != "semantic":
        return {"error": f"there is no tool called {name}"}
    key, value = str(args.get("key") or "").strip(), str(args.get("value") or "").strip()
    if not key or not value:
        return {"error": "remember_fact needs a key and a value"}
    return store.remember(case_id, key, value)


def transcript(message: str, run: "CaseRun") -> str:
    """One case as text: the customer's message, each tool call and result, the reply."""
    lines = [f"Customer: {message}"]
    for event in run.events:
        args = json.loads(event.arguments_json or "{}") if event.arguments_json else {}
        reply = args.pop("reply", None) if isinstance(args, dict) else None
        lines.append(f"Agent called {event.name} {json.dumps(args, ensure_ascii=False)}")
        lines.append(f"Result: {event.result_json[:RESULT_CHARS]}")
        if reply:
            lines.append(f"Agent replied: {reply}")
    return "\n".join(lines)


def summary_request(base: GenerationRequest, text: str, case_id: str) -> GenerationRequest:
    """The episodic note for one finished case: one call, no tools."""
    return base.model_copy(
        update={
            "system": SUMMARY_SYSTEM,
            "messages": (user(text),),
            "tools": None,
            "tool_choice": None,
            "max_output_tokens": SUMMARY_OUTPUT_TOKENS,
            "metadata": {**base.metadata, "case_id": case_id, "step": "memory", "turn": "memory"},
        }
    )


def depends_on_memory(facts: "CaseFacts") -> bool:
    """A later case whose expected outcome differs from what the policy gives with nothing
    remembered: no stated preference, no earlier goodwill refund, no earlier repairs."""
    from lab.agent.case_draw import expected_for
    from lab.agent.policy import load_policy

    if (facts.sequence_position or 0) < 2:
        return False
    policy = load_policy()
    for appliance, expected in zip(facts.appliances, facts.expected, strict=True):
        blank = appliance.model_copy(
            update={"goodwill_in_last_year": False, "earlier_repairs_same_fault": 0}
        )
        alone = expected_for(policy, blank, facts.region, None)
        if (alone.decision, alone.reason, alone.visit_time_of_day) != (
            expected.decision,
            expected.reason,
            expected.visit_time_of_day,
        ):
            return True
    return False
