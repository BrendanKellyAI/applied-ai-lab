"""S5 E2: step one case through the minimal loop (`src/lab/agent/minimal_loop.py`). No new calls.

    uv run python episodes/s5-e2-tool-calling-loop/demo.py [CASE_ID] [--cache DIR]

With the response cache from E1's run (the main checkout's `.cache`), every model reply comes
from that run: the minimal loop sends the same requests E1's agent sent, so none is new, and a
request the cache does not hold stops the demo instead of calling the API. Without the cache,
the mock oracle stands in for the model (it follows the case's correct path). Writes
`results/minimal-<case>.md`: each request, the tool the model asked for, the code that ran it,
the result, and the next turn.
"""

import argparse
import inspect
import json
from pathlib import Path

from lab.agent import tools as tool_code
from lab.agent.caller import ModelCaller
from lab.agent.config import load_experiment
from lab.agent.env import CaseEnv
from lab.agent.instructions import first_message, system_prompt
from lab.agent.kb import KeywordKB
from lab.agent.minimal_loop import run_agent
from lab.agent.mock_agent import oracle
from lab.agent.run import knowledge_base, load_cases
from lab.agent.tool_specs import tool_specs
from lab.agent.tools import HarnessRules, run_tool
from lab.cache import ResponseCache
from lab.providers.base import GenerationRequest
from lab.providers.mock import MockProvider

HERE = Path(__file__).parent
ROOT = HERE.parents[1]
MAIN = ROOT.parents[2] if ROOT.parent.name == "worktrees" else ROOT
E1 = ROOT / "episodes" / "s5-e1-agents-or-pipelines" / "config.yaml"
RESULT_CHARS = 300
# Tools whose code is not a function of the same name in lab.agent.tools.
ELSEWHERE = {
    "ask_customer": "`lab.agent.people.customer_reply` (the simulated customer)",
    "request_approval": "`lab.agent.people.approve` (the simulated approver)",
    "search_knowledge_base": "the knowledge base's `search` (`lab.agent.kb`)",
}


class CacheOnly:
    """A provider that never calls out: every request must already be in the cache."""

    def validate(self, request: GenerationRequest) -> None:
        return None

    def generate(self, *args: object, **kwargs: object):
        raise RuntimeError("a request missed the cache; the demo makes no new calls")

    embed = generate


def loop_lines() -> int:
    source = inspect.getsource(run_agent)
    return len([line for line in source.splitlines() if line.strip()])


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("case_id", nargs="?", default="T-001")
    parser.add_argument("--cache", type=Path, default=MAIN / ".cache")
    args = parser.parse_args()
    arm = next(a for a in load_experiment(E1).arms if a.name == "agent")
    case = next(c for c in load_cases(["test", "dev"]) if c.facts.case_id == args.case_id)
    env = CaseEnv.open(case.facts)
    if args.cache.exists():
        caller = ModelCaller({"openai": CacheOnly()}, ResponseCache(args.cache))
        kb = knowledge_base(arm, caller, args.cache, HERE / "results" / "kb")
        source = "E1's run, from the response cache"
    else:
        mock = MockProvider(respond=oracle({case.facts.case_id: case.facts}))
        caller = ModelCaller({"openai": mock}, ResponseCache(HERE / "results" / "mock-cache"))
        kb, source = KeywordKB(), "the mock oracle"
    email = str(env.customer()["email"])
    first = first_message(case.facts, case.message, email, attach_images=True)
    request = GenerationRequest(
        provider="openai",
        model=arm.model.model,
        system=system_prompt(arm.instructions, env),
        messages=(first,),
        tools=tool_specs(arm.tools, style=arm.descriptions, strict=arm.strict_schemas),
        tool_choice="auto",
        max_output_tokens=arm.model.max_output_tokens,
        reasoning=arm.model.reasoning,
        metadata={"case_id": case.facts.case_id},
    )
    rules = HarnessRules()
    lines = [f"# Case {case.facts.case_id} through the minimal loop", ""]
    lines += [f"Model replies: {source}. The loop function is {loop_lines()} lines.", ""]
    lines += ["## The customer's message", "", case.message.strip(), ""]
    turn = {"n": 0}

    def call_model(req: GenerationRequest):
        turn["n"] += 1
        reply, _ = caller(req)
        lines.extend([f"## Turn {turn['n']}: the model reads {reply.input_tokens:,} tokens", ""])
        if reply.text.strip():
            lines.extend([f"The model says: {reply.text.strip()}", ""])
        if not reply.tool_calls:
            lines.extend(["It asks for no tool, so the loop stops.", ""])
        return reply

    def act(name: str, arguments: dict) -> dict:
        lines.append(f"- The model asks for `{name}({json.dumps(arguments)})`.")
        if name in ELSEWHERE:
            where = ELSEWHERE[name]
        elif getattr(tool_code, name, None) is not None:
            where = f"`lab.agent.tools.{name}`"
        else:
            where = "nothing: there is no such tool, so an error goes back"
        lines.append(f"  - Your code runs it: {where}.")
        result = run_tool(env, kb, rules, name, arguments)
        text = json.dumps(result, ensure_ascii=False, default=str)
        short = text if len(text) <= RESULT_CHARS else text[:RESULT_CHARS] + " ..."
        lines.extend([f"  - The result goes back: {short}", ""])
        return result

    _, stop = run_agent(call_model, request, act, env.all_closed)
    lines.append(f"## Stopped: {stop}")
    out = HERE / "results" / f"minimal-{case.facts.case_id}.md"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    print(out)


if __name__ == "__main__":
    main()
