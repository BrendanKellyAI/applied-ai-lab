# S5 E14 deck handover: MCP

For the content agent. An experiment: Halvard's tools wrapped as two MCP servers, the season's
best agent run through them on the 236 test cases, and a second client connected.

## Sources of truth

- `episodes/s5-e14-mcp/README.md`, `PREREGISTRATION.md`, `ESTIMATE.md`.
- `results/analysis.json` (`definitions`, `per_case`, `arms`, `timing`) and
  `results/claims.json`.
- `results/second-client.md`: the second client's listing and calls.
- Code: `src/lab/agent/mcp_tools.py`.

Branch `s5`.

## Names

| | Value |
|---|---|
| Episode code | S5 E14 |
| Title | MCP: sharing tools with the Model Context Protocol |
| Hub slug | `mcp` |
| Deck file | `bk-s5-e14-mcp-v1.pdf` |
| Hub format | `explainer` |

## The argument

- **MCP is a transport.** The same tools over MCP: the model saw identical requests, the cases
  ended identically.
- **So the reason to use it is reach:** the second agent or client that needs the same tool.
- **Reach is exposure.** An MCP server is access to your systems. Scope servers by permission,
  give each client only what it needs, keep the rules inside the server.

## Teach before results

**Terms to define:** MCP, server, client, host, tool listing, transport (stdio, HTTP), tool
hints (read only, destructive), A2A.

**Drawn:** the loop, a client, two servers (records, actions) and Halvard's systems behind
them; a second client connected to records only.

## Setup before results

| Server | Tools | Hint |
|---|---|---|
| Records | Look up order, check cover, search knowledge base, read past cases, ask the customer | Read only |
| Actions | Book visit, issue refund, request approval, close case | Destructive |

Two arms, same agent (E9's rules in code): tools called directly, or over MCP.

## Evidence

| Figure | What it measures | Source |
|---|---|---|
| 9 of 9 | Tool definitions identical over MCP | `definitions` |
| 928 of 928 | Test requests that were cache hits on the direct arm's | `per_case` |
| 218 and 218 | Resolved, direct and over MCP | `arms.<arm>.resolved` |
| 236 of 236 | Cases with identical tool results and end state | `per_case` |
| About 30 ms | A tool call, either way, on a laptop | `timing` |

## Cost

Nothing new: the runs came from E9's cache.

## Slide ideas

1. **"We will need these tools in three places."** Copy them, or wrap them once?
2. **What MCP is:** host, client, server, tools; one diagram.
3. **Halvard's two servers:** records and actions, with their hints.
4. **Prediction.** "Does the agent do better, worse or the same through MCP?"
5. **Reveal:** 928 of 928 requests identical; 236 of 236 cases.
6. **The second client:** `results/second-client.md` as a screenshot; the actions server
   refusing a read.
7. **The catch:** an MCP server is access to your systems. Who can connect, and to what?
8. **A2A, one slide:** agents to agents, with cards; E13's handoff as the in-house version. Not
   built.
9. **The rule.**
10. **Series map** (last slide), E14 marked, with S11.

## For leaders

**Ask your team:** "Which of our systems can an agent reach through MCP, and who decided which
servers each client gets?"

## Decision rule (proposed)

**"Wrap a tool once in MCP when more than one agent or client needs it, and give each client
only the servers it needs."**

## Next

E15, agent frameworks: what to build and what to adopt.

## Careful with

- **A parity run, not a contest:** MCP was expected to change nothing, and did not.
- **Our own client** kept the tool order; another client may not, and the order is part of the
  prompt.
- **No authentication was built;** the servers are local, one case each.
- **MCP Inspector and Claude Desktop were not connected** (download, account). Screenshots for
  the deck need Brendan to run them; the commands are in the README.
- Prompt injection through tool results and shared servers is S11's subject.

## From practice

_Brendan to add one anonymised line from his own practice._
