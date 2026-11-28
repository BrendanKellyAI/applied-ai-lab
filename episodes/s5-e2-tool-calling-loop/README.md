# S5 E2: Tool calling: building the agent loop from scratch

What is an agent, in code? E2 shows that E1's agent is one short loop: the model asks for a
tool, your code runs it, the result goes back, and it repeats until the model stops asking or
the case is closed. E2 makes no new model calls: every reply comes from E1's run. The plan is in
[`PREREGISTRATION.md`](PREREGISTRATION.md).

**Result: the whole agent loop is 15 lines, and it sends exactly the requests E1's agent sent.**

## The loop

`src/lab/agent/minimal_loop.py`:

```python
def run_agent(call_model, request, run_tool, is_done, max_turns=16):
    history = list(request.messages)
    for _ in range(max_turns):
        reply = call_model(request.model_copy(update={"messages": tuple(history)}))
        if not reply.tool_calls:
            return history, "no_tool_call"
        history.append(Message(role="assistant", text=reply.text, tool_calls=reply.tool_calls))
        for call in reply.tool_calls:
            result = run_tool(call.name, call.arguments())
            text = json.dumps(result, ensure_ascii=False, default=str)
            history.append(tool_result(call, text, is_error="error" in result))
        if is_done():
            return history, "closed"
    return history, "cap_turns"
```

- **The model never runs anything.** It returns a tool name and arguments as text. Your code
  decides whether and how to run them.
- **The whole history goes back every turn.** The model keeps no memory between calls. This is
  why an agent reads about ten times the tokens of a fixed pipeline (E1), and why caching
  matters so much to its cost.
- **Errors go back as results.** A failing tool returns an error the model can read. E3 showed
  that ending the run at the first error instead loses 14 of 207 resolved cases.
- **Everything else in the full harness** (`src/lab/agent/loop.py`) is bookkeeping: caps on
  tool calls and tokens, the audit log, scoring, and E4's patterns.

## It is the same loop

On the mock provider, the minimal loop and the full harness send identical requests on the same
cases (`tests/agent/test_minimal_loop.py`). So E1's case T-001 steps through the minimal loop
entirely from E1's cached replies, with no new call (`demo.py`, writing
[`results/minimal-T-001.md`](results/minimal-T-001.md)). For each turn it shows the tokens the
model read, the tool it asked for, the code that ran it, and the result that went back.

**T-001 in four lines:**

1. The model looks up order H-101510 and reads Grace's past cases.
2. The order is someone else's cooker hood, so the model asks Grace for the right number.
3. She gives H-101501; the model looks it up, checks the warranty and books the repair.
4. It closes the case, and the loop stops: closed.

## What the loop does with poorly described tools

From E3's runs on the 236 test cases, reported without a pass mark
(`results/analysis.json`):

| Tools | Tool calls a case | Turns a case | Unknown tool asked for | Unreadable arguments | Tool errors a case |
|---|---|---|---|---|---|
| Clear descriptions (E1's agent) | 5.26 | 3.86 | 0 | 0 | 0.09 |
| One-word names and descriptions | 5.24 | 3.82 | 0 | 0 | 0.13 |
| Clear, with strict schemas | 5.19 | 3.78 | 0 | 0 | 0.07 |

The model never asked for a tool that does not exist and never sent arguments that could not be
read, even with one-word names. Short descriptions led to more tool errors (a tool refusing its
arguments), and the model recovered from most of them on the next turn.

## Decision rule (proposed)

"Before reaching for an agent framework, write the loop yourself: it is fifteen lines. Then you
know exactly what the model sees, what runs, and what it costs."

**Ask your team:** "Could each of us draw our agent's loop on a whiteboard, and say what goes
back to the model after a tool fails?"

## Run it

```bash
uv run python episodes/s5-e2-tool-calling-loop/demo.py T-001
uv run python episodes/s5-e2-tool-calling-loop/analyse.py
uv run pytest tests/agent/test_minimal_loop.py
```

With the response cache from E1's run, `demo.py` reads every reply from it, and a request the
cache does not hold stops it rather than calling the API. Without the cache, the mock oracle
stands in for the model and follows the case's correct path.
