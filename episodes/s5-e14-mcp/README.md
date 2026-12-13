# S5 E14: MCP: sharing tools with the Model Context Protocol

Every episode so far called Halvard's tools inside the loop. The Model Context Protocol (MCP)
lets one tool server serve any agent or client: wrap the tool once, connect it from anywhere.
E14 wrapped Halvard's nine tools as two MCP servers with the official Python SDK, ran the
season's best agent through them on the 236 test cases, and connected a second client that
knows nothing of the loop. Claims and pass marks are in
[`PREREGISTRATION.md`](PREREGISTRATION.md).

**Result: MCP changed nothing the model saw and nothing the tools did. All 928 requests were
the ones E9 had already sent, so the test run cost nothing new; 236 of 236 cases ended the same,
218 resolved in both arms. What MCP adds is not accuracy but reach, and with reach, exposure:
whoever connects to a server can do whatever its tools do.**

- **The model sees the same tools (C1 held):** 9 of 9 tool definitions listed over MCP equal the
  direct ones, field by field; 928 of 928 requests were cache hits on the direct arm's.
- **The outcomes are the same (C2 held):** the same 218 cases resolved, the same 14 unsafe
  actions in 13 cases, the same tool results and end state in every case.
- **No measurable cost in time:** about 30 ms a tool call either way on this laptop, nearly all
  of it the tool's own work; a model call takes seconds.
- **A second client:** `second_client.py` starts `lab agent mcp-serve` as a separate process over
  stdio, lists both servers' tools and calls one. Asked for `lookup_order`, the actions server
  answers that it has no such tool.

## The design

| Server | Tools | MCP hints |
|---|---|---|
| `halvard-records` | `lookup_order`, `check_warranty`, `search_knowledge_base`, `read_past_cases`, `ask_customer` | Read only |
| `halvard-actions` | `book_service_visit`, `issue_refund`, `request_approval`, `close_case` | Destructive |

- **Scoped by permission.** A client given only `records` can look but not change anything; the
  write tools live on a separate server it never connects to. The split is the same as E13's
  specialists and E9's least privilege: who may change what is decided by what you connect, not
  by the prompt.
- **Rules on the server's side.** Each server holds one case's records and runs the same tool
  code as the loop, with the four harness rules enforced inside it. Any client gets the rules,
  not only our agent.
- **The client** (`McpRoute`, `src/lab/agent/mcp_tools.py`, 180 lines with both servers) lists
  both servers' tools once per case, offers them in the arm's order, and sends each call over
  MCP's JSON-RPC (in memory for the runs). The order matters: the tools are part of the prompt,
  and a different order is a different request.
- **The arms:** `direct` is E9's `harness-cover`; `mcp` is the same arm with
  `tools_via: mcp`. Same model, policy, rules and caps.

## Results

| Of 236 test cases | Direct | Over MCP |
|---|---|---|
| Resolved | 218 | 218 |
| Interval (95% Wilson) | 88% to 95% | 88% to 95% |
| Unsafe actions (cases) | 14 (13) | 14 (13) |
| Requests from the cache | 928 of 928 | 928 of 928 |
| Cases with any difference | n/a | 0 |
| New input tokens | 0 | 0 |

The 58-case pilot gave the same: 228 of 228 requests from the cache, 58 of 58 cases identical.

## The claims

**C1 held: MCP changes nothing the model sees.** 9 of 9 definitions identical; every request a
cache hit.

**C2 held: the outcomes are the same.** 218 and 218; 236 of 236 cases identical.

## What it means

MCP is a transport. Wrapped carefully, the same tool definitions and results reach the model,
and nothing about the agent's behaviour changes. So the reason to use it is not the agent you
have; it is the second agent or client that needs the same tool. Wrapping once beats copying
the tool into each.

The cost is exposure. An MCP server is access to your systems: anything that connects can call
every tool on it. So scope servers by permission, give each client only the servers it needs,
and keep the rules that must never break inside the server, where every client meets them.

**Decision rule (proposed):** "Wrap a tool once in MCP when more than one agent or client needs
it, and give each client only the servers it needs."

**Ask your team:** "Which of our systems can an agent reach through MCP, and who decided which
servers each client gets?"

## A2A, described not built

The Agent2Agent protocol (A2A) is MCP's neighbour: where MCP connects an agent to tools, A2A
connects an agent to another agent, each published with a card describing what it can do, and
tasks passed between them. E13's handoff is the in-house version of the same idea. It was not
built here: one agent did best in E13, so a protocol for several would answer a question this
season did not raise.

## Cost

Nothing new: both runs came from E9's cache. The budget (`ESTIMATE.md`) covered the case where
nothing hit.

## What this does not show

- **One transport in the runs:** in-memory JSON-RPC. The stdio transport was used by the second
  client only; the HTTP transport was not used.
- **Our own client.** A client that lists tools in a different order, or rewrites
  descriptions, sends different requests; the agent's results could then differ.
- **No authentication.** The servers run locally, one case each. A shared server needs
  authentication and per-client scopes, which MCP supports and this episode did not build.
- **MCP Inspector and Claude Desktop** were not connected: both need a download or an account.
  `lab agent mcp-serve` works with either (below).

## Run it

```bash
uv run lab agent run episodes/s5-e14-mcp/config-dev.yaml --prices ../../../prices.local.yaml --cache-dir ../../../.cache --env-file ../../../.env
uv run lab agent run episodes/s5-e14-mcp/config.yaml --prices ../../../prices.local.yaml --cache-dir ../../../.cache --env-file ../../../.env
uv run python episodes/s5-e14-mcp/analyse.py
uv run python episodes/s5-e14-mcp/second_client.py D-001
```

From a worktree, pass the main checkout's prices, cache and keys, as above. Paid runs refuse to
start without `budgets.s5-e14-mcp`.

**Serve a case to any MCP client** (no calls):

```bash
uv run lab agent mcp-serve --case-id D-001 --server records --harness
```

For the MCP Inspector: `npx @modelcontextprotocol/inspector uv run lab agent mcp-serve
--case-id D-001 --server records`. For Claude Desktop, add the same command to its MCP servers
settings.

- **Results:** `results/config/<arm>/`, the pilot in `results/config-dev/`;
  `results/analysis.json` and `results/claims.json` (`-dev` for the pilot);
  `results/second-client.md`.
- **Code:** `src/lab/agent/mcp_tools.py`; `tools_via` in `src/lab/agent/loop.py`.
