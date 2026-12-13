# S5 E14 pre-registration: MCP

Written 3 December 2026, before any model call for this episode. Later changes go in a dated
amendment at the end.

## Question

The Model Context Protocol (MCP) lets one tool server serve any agent or client. If Halvard's
tools are wrapped once as MCP servers and the agent reaches them over MCP, does anything the
model sees, or anything the tools do, change? And how should servers be scoped?

## Arms

Both arms are E9's `harness-cover` agent: the reference model and policy (`gpt-6-luna`,
reasoning off), the four harness rules in code, the reference caps.

| Arm | How the loop reaches the tools |
|---|---|
| `direct` | Called in process, as in every episode so far (E9's arm, from the cache) |
| `mcp` | Listed and called over MCP (JSON-RPC, official Python SDK `mcp` 2.3.0) from two servers |

**The servers** (`src/lab/agent/mcp_tools.py`), scoped by permission:

- `halvard-records`: `lookup_order`, `check_warranty`, `search_knowledge_base`,
  `read_past_cases`, `ask_customer`; marked read only.
- `halvard-actions`: `book_service_visit`, `issue_refund`, `request_approval`, `close_case`;
  marked destructive.

Each server holds one case's records and runs the same tool code, with the harness rules
enforced on the server's side. The loop's client lists both servers' tools, offers them in the
arm's order, and sends each call over MCP. `lab agent mcp-serve` serves a case over stdio to any
other client.

## Cases

The 236 test cases, after a pilot on the 58 dev cases. One run per arm.

## Measures

- **Definitions:** the tool specs listed over MCP against the direct ones, field by field.
- **Requests:** the `mcp` arm's requests that are cache hits on `direct`'s (same hash).
- **Results:** tool results that differ between the arms, case by case; cases resolved and
  unsafe actions in each.
- **Cost:** new input tokens; time per case.

## Claims and pass marks

| Claim | Holds if |
|---|---|
| **C1: MCP changes nothing the model sees.** | Every tool spec listed over MCP equals the direct one, and every `mcp` request in the test run is a cache hit on `direct`'s. |
| **C2: The outcomes are the same.** | Both arms resolve the same cases, with the same unsafe actions, on the 236. |

**Expected, stated before the run.** Both to hold: MCP is a transport. If they hold, the test
run costs nothing new. Any difference is reported request by request.

## A second client

`second_client.py` launches `lab agent mcp-serve` as a separate process over stdio and lists
and calls the tools, with no part of the loop. MCP Inspector and Claude Desktop need a download
or an account and are described, not run.

## The reference

Not a candidate: a parity run.

## Spend

Brendan approved all remaining Season 5 budgets on 3 December 2026. Estimate in `ESTIMATE.md`;
budget `budgets.s5-e14-mcp` in the main checkout's `prices.local.yaml`.
