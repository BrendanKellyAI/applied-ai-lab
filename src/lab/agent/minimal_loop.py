"""S5 E2: the whole agent loop, in one function to read in one sitting.

The model is asked what to do. If it asks for tools, your code runs them and the results go back
into the conversation. Repeat until the work is done, or the model stops asking, or the turns
run out. `lab.agent.loop` is this loop with caps, an audit log, harness rules and E4's patterns
around it; on the same case it sends the same requests (`tests/agent/test_minimal_loop.py`).
"""

import json

from lab.providers.messages import Message, tool_result


def run_agent(call_model, request, run_tool, is_done, max_turns=16):
    """Returns the conversation and why it stopped: closed, no_tool_call or cap_turns."""
    history = list(request.messages)
    for _ in range(max_turns):
        reply = call_model(request.model_copy(update={"messages": tuple(history)}))
        if not reply.tool_calls:  # The model answered instead of asking for a tool.
            return history, "no_tool_call"
        history.append(Message(role="assistant", text=reply.text, tool_calls=reply.tool_calls))
        for call in reply.tool_calls:  # Your code acts: the model only asked.
            result = run_tool(call.name, call.arguments())
            text = json.dumps(result, ensure_ascii=False, default=str)
            history.append(tool_result(call, text, is_error="error" in result))
        if is_done():
            return history, "closed"
    return history, "cap_turns"
