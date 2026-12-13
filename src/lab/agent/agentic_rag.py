"""S5 E5's agent arms: a model answers a question with the Season 2 reference retrieval as its
one tool, searching as often as it chooses, up to a cap.

Each search returns the same whole passages the S2 reference puts in its prompt (the top five
after vector search, the public and current filter, and the rerank), numbered across the whole
run as [P1], [P2] and so on, so the answer cites them as the S2 reference does. A search after
the cap returns an error telling the model to answer from what it has. The judge then reads
every passage the agent was given, as it reads the pipeline's five.
"""

import json
from dataclasses import dataclass, field

from lab.agent.caller import ModelCaller
from lab.agent.kb import KnowledgeBase
from lab.providers.base import GenerationRequest
from lab.providers.messages import Message, ToolCall, ToolSpec, tool_result, user
from lab.rag.chunk import Chunk
from lab.rag.corpus import Item

TOOL = "search_knowledge_base"
SEARCH_SPEC = ToolSpec(
    name=TOOL,
    description=(
        "Search Halvard Home's documents: policies and support articles. Returns the five most "
        "relevant passages, numbered. Search once for each fact you need; a question can need "
        "facts from several documents, or one fact that tells you what to search for next."
    ),
    parameters={
        "type": "object",
        "properties": {"query": {"type": "string", "description": "What to search for."}},
        "required": ["query"],
        "additionalProperties": False,
    },
)
INSTRUCTION = (
    "You answer customers' questions about Halvard Home, an invented appliance maker. Use the "
    "search tool to find the passages you need, and answer using only those passages. After "
    "each claim, cite the passage it comes from, as [P1], [P2] and so on. If the passages do "
    "not contain the answer, reply that you could not find it. You may search at most "
    "{searches} times."
)
MAX_TURNS = 12


@dataclass
class AgentAnswer:
    item_id: str
    text: str
    queries: list[str] = field(default_factory=list)
    chunks: list[Chunk] = field(default_factory=list)
    turns: int = 0
    input_tokens: int = 0
    output_tokens: int = 0
    request_hashes: list[str] = field(default_factory=list)
    stop: str = "answered"

    def record(self) -> dict[str, object]:
        return {
            "id": self.item_id,
            "answer": self.text,
            "queries": self.queries,
            "searches": len(self.queries),
            "chunk_ids": [c.chunk_id for c in self.chunks],
            "turns": self.turns,
            "input_tokens": self.input_tokens,
            "output_tokens": self.output_tokens,
            "request_hashes": self.request_hashes,
            "stop": self.stop,
        }


def _search(answer: AgentAnswer, kb: KnowledgeBase, call: ToolCall, cap: int) -> str:
    try:
        query = str(call.arguments().get("query", "")).strip()
    except ValueError:
        return json.dumps({"error": 'could not read the arguments; send {"query": ...}'})
    if len(answer.queries) >= cap:
        return json.dumps({"error": f"no searches left (the limit is {cap}); answer now"})
    answer.queries.append(query)
    found = kb.chunks(query)
    seen = {c.chunk_id: n for n, c in enumerate(answer.chunks, start=1)}
    labelled = []
    for chunk in found:
        if chunk.chunk_id not in seen:
            answer.chunks.append(chunk)
            seen[chunk.chunk_id] = len(answer.chunks)
        labelled.append(f"[P{seen[chunk.chunk_id]}] {chunk.title}\n{chunk.text.strip()}")
    return "\n\n".join(labelled) or "No passages found."


def answer_item(
    item: Item,
    caller: ModelCaller,
    kb: KnowledgeBase,
    base: GenerationRequest,
    *,
    searches: int,
    arm: str,
) -> AgentAnswer:
    """Run the agent on one question until it answers without searching, or runs out of turns."""
    answer = AgentAnswer(item_id=item.id, text="")
    history: list[Message] = [user(item.question)]
    for turn in range(MAX_TURNS):
        request = base.model_copy(
            update={
                "system": INSTRUCTION.format(searches=searches),
                "messages": tuple(history),
                "tools": (SEARCH_SPEC,),
                "tool_choice": "auto",
                "metadata": {"item": item.id, "arm": arm, "turn": str(turn)},
            }
        )
        result, _ = caller(request)
        answer.turns += 1
        answer.input_tokens += result.input_tokens
        answer.output_tokens += result.output_tokens
        answer.request_hashes.append(result.request_hash)
        if not result.tool_calls:
            answer.text = result.text.strip()
            return answer
        history.append(Message(role="assistant", text=result.text, tool_calls=result.tool_calls))
        for call in result.tool_calls:
            text = (
                _search(answer, kb, call, searches)
                if call.name == TOOL
                else json.dumps({"error": f"there is no tool called {call.name}"})
            )
            history.append(tool_result(call, text, is_error=text.startswith('{"error"')))
    answer.stop = "cap_turns"
    return answer
