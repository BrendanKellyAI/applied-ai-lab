# S5 E15: Agent frameworks: build the loop or adopt one

No new model calls. This episode turns the season's results into a decision: which parts of an
agent to build yourself, and which to take from a framework or a managed platform. It sets what
this repo built for Halvard Home, episode by episode, against what LangGraph, the OpenAI Agents
SDK, Google's Agent Development Kit (ADK) and two managed platforms say they provide.

**The short answer: the loop is 15 lines, and no framework writes your rules. A framework pays
for itself in the plumbing around the loop (pausing and resuming, sessions, tracing, handoffs,
hosting) once you need several of those at once. The parts that moved this season's results
(rules in code, the sandbox, the finish test) are yours to write whichever you choose.**

Product names and features are as the documentation showed them on 3 December 2026. They change
quickly: check them again before publishing.

## What this repo built, and what it bought

Lines are this repo's own Python (`src/lab/agent/`), counted on 3 December 2026, including
docstrings. Each part was built for one episode and tested there.

| Part | Episode | Lines here | What it changed on Halvard's cases |
|---|---|---|---|
| The loop | E2 | 15 (`minimal_loop.py`) | It is the agent: the same requests as the full harness |
| Tool definitions and errors | E3 | 312 (`tool_specs.py`) | Returning tool errors beat raising them by 14 cases |
| Rules in code | E9 | about 90 of `tools.py` | Unsafe cases 24 to 13; resolved 207 to 218 |
| Sandbox for agent-written code | E10 | 463 (`sandbox.py`, `sandbox_guard.py`) | 28 of 28 escape attempts stopped; diagnoses 25 to 34 |
| Pause and resume for approval | E11 | 62 (`checkpoint.py`) and about 60 of the loop | 236 of 236 resumed cases matched an uninterrupted run |
| Finish test and stops | E12 | 230 (`finish.py`) | Correct diagnoses 35 to 45 of 45 |
| Memory between cases | E7 | 212 (`memory.py`, `lessons.py`) | 40 against 30 of 50 memory cases |
| Context for long cases | E8 | 191 (`context.py`) | None beat keeping the whole history |
| Handoffs between agents | E13 | 146 (`team.py`) and about 30 of the loop | A team resolved 204 or 215 against one agent's 218, at 1.5 times the tokens |
| Cache, replay and audit | all | 210 (`cache.py`, `caller.py`) and the audit log | Every run replayable at no cost |

The loop, with every episode's options, is 602 lines (`loop.py`). Most of it is the plumbing
in the lower rows.

## What each option gives you

From each project's own documentation, read 3 December 2026. A cell says what the documentation
describes, not what we tested; "not checked" means the pages read did not cover it.

| Part | Your own code | LangGraph | OpenAI Agents SDK | Google ADK | Managed platform |
|---|---|---|---|---|---|
| The loop | 15 lines | `create_agent` (LangChain, on LangGraph) | `Agent` and `Runner` | `Agent`, run by `adk run` or a runner | Hosted: you send events to a session |
| Tool definitions | You write the schemas | From typed functions (`@tool`) | From typed functions | From typed functions with docstrings | Built-in tool sets; MCP servers |
| Rules in code | You write them | You write them (middleware) | You write them (tool guardrails) | You write them (callbacks) | AgentCore: a policy check on each tool call through its gateway |
| Sandbox | You build it (E10) | Not checked | Not checked | Not checked | Yes: Claude Managed Agents' cloud sandbox; AgentCore's per-session microVM and code interpreter |
| Approval, pause, resume | You build it (E11) | `interrupt()` with a checkpointer, resumed with `Command` | `needs_approval` on a tool; the run returns its interruptions to resume | Action confirmations | Sessions you can steer or interrupt |
| Sessions and state | You build them | Checkpointers, by thread | Sessions (SQLite, SQLAlchemy, Redis and others) | Sessions, state and memory | Stored by the service |
| Handoffs | You build them (E13) | Not checked (subagents in its Deep Agents) | `handoffs=[...]`, or agents as tools | Workflow agents and routing | AgentCore runs any of these frameworks |
| Finish test | You write it (E12) | You write it | You write it (output guardrails) | You write it (callbacks) | You write it |
| Tracing | Your audit log and replays | LangSmith (a separate service) | Trace viewer in OpenAI's dashboard | Logging, metrics and traces | AgentCore: OpenTelemetry to CloudWatch |
| MCP | E14: two servers, official SDK, about 180 lines | Not checked | Yes | MCP tools; an agent as an MCP server | Yes |

The managed platforms are Anthropic's Claude Managed Agents (in beta) and Amazon Bedrock
AgentCore. A managed platform runs the loop, the sandbox and the state for you: you give up
control of the loop and pay for hosting, and your data lives with the provider (Claude Managed
Agents' documentation says sessions are stored server-side until you delete them).

## The same agent in each

Each snippet is the shape the documentation shows for one agent with one tool. **None was run
in this repo.** They are written from the pages listed, 3 December 2026; package versions were
not pinned. Check each against its current page before showing it.

**Your own (this repo, run in E2):** `src/lab/agent/minimal_loop.py`.

```python
for _ in range(max_turns):
    reply = call_model(request.model_copy(update={"messages": tuple(history)}))
    if not reply.tool_calls:
        return history, "no_tool_call"
    history.append(Message(role="assistant", text=reply.text, tool_calls=reply.tool_calls))
    for call in reply.tool_calls:
        history.append(tool_result(call, json.dumps(run_tool(call.name, call.arguments()))))
```

**LangGraph** (`pip install -U langgraph`; `create_agent` from the `langchain` package).
Source: docs.langchain.com/oss/python/langchain/agents.

```python
from langchain.agents import create_agent
from langchain.tools import tool

@tool
def check_warranty(serial: str) -> str:
    """Check an appliance's warranty cover by serial number."""
    ...

agent = create_agent(model="openai:gpt-6-luna", tools=[check_warranty])
agent.invoke({"messages": [{"role": "user", "content": "My dryer will not heat."}]})
```

**OpenAI Agents SDK** (`pip install openai-agents`). Source:
openai.github.io/openai-agents-python/quickstart. The pages differ on the tool decorator's
name and import; check it against the installed version.

```python
from agents import Agent, Runner, function_tool

@function_tool
def check_warranty(serial: str) -> str:
    """Check an appliance's warranty cover by serial number."""
    ...

agent = Agent(name="Warranty", instructions="Resolve the case.", tools=[check_warranty])
result = Runner.run_sync(agent, "My dryer will not heat.")
print(result.final_output)
```

**Google ADK** (`pip install google-adk`, Python 3.10 or later). Source:
adk.dev/get-started/python. Run with `adk run`; ADK's web interface is not meant for production.

```python
from google.adk.agents.llm_agent import Agent

def check_warranty(serial: str) -> dict:
    """Check an appliance's warranty cover by serial number."""
    ...

root_agent = Agent(model="gemini-flash-latest", name="warranty_agent",
                   instruction="Resolve the case.", tools=[check_warranty])
```

**Claude Managed Agents** (`pip install anthropic`; beta). Source:
platform.claude.com/docs/en/managed-agents/quickstart. You create an agent, an environment
(the sandbox) and a session, then send events to the session and stream its events back:
`client.beta.agents.create(...)`, `client.beta.environments.create(...)`,
`client.beta.sessions.create(...)`, `client.beta.sessions.events.send(...)`.

**Amazon Bedrock AgentCore.** Source: docs.aws.amazon.com/bedrock-agentcore. Driven from its
CLI (`agentcore create`, `deploy`, `invoke`) around an agent written in another framework.

## The decision

| If | Then |
|---|---|
| One agent, a few tools, no pauses | Write the loop. It is 15 lines, and you can read every request. |
| You need pause and resume, sessions and tracing together | A framework: these are the parts you would otherwise rebuild (E11 took a checkpoint format, a resume path and a test that it matches). |
| Several agents handing work on | A framework's handoffs, after E13's question: can you name a reason to split? |
| Agent-written code, or no wish to run infrastructure | A managed platform's sandbox and runtime, if your data may live there. |
| Rules the business depends on | Your code, in any option: no framework knows your refund limit (E9). |
| Knowing the agent is finished | Your code: a finish test is about your data (E12). |

Whatever you choose, keep three things you can inspect: every request sent, every tool call
and its result, and a way to replay a case. This season could explain every result because it
could replay every case.

**Decision rule (proposed):** "Build the loop yourself until you know what you need; adopt a
framework for the parts you would otherwise rebuild. The rules, the sandbox's limits and the
finish test stay yours."

**Ask your team:** "Which parts of our agent did we write, which did the framework give us, and
could we replay yesterday's worst case?"

## What this does not show

- **No framework was run here.** The table is their documentation, not a test.
- **Costs of the platforms** (hosting, tracing services) are left to S6; rollout to S12.
- **Line counts** measure this repo's choices, written for experiments; production code differs.
