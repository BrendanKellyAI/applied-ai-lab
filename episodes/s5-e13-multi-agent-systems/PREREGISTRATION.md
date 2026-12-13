# S5 E13 pre-registration: multi-agent systems

Written 3 December 2026, before any model call for this episode. Later changes go in a dated
amendment at the end.

## Question

Designs often show a fleet of agents: a router and specialists, each with a narrow job. When do
specialists beat one agent with every tool, and what does the coordination cost? What is lost
when one agent hands a case to the next, and do planted instructions travel with it?

## Arms

Every arm is the reference agent's model and policy (`gpt-6-luna`, reasoning off) with the four
harness rules on (`later_episodes_harness`), the reference caps (16 turns, 24 tool calls, 150,000
input tokens) and images attached. The caps are the same in every arm: handoffs spend turns, and
that is part of their cost.

| Arm | Who acts | At a handoff the next agent reads |
|---|---|---|
| `single` | One agent with all nine tools (E9's `harness-cover`, so it runs from the cache) | n/a |
| `shared` | Triage, then warranty, service or refunds (`src/lab/agent/team.py`) | The whole conversation so far |
| `brief` | The same team | Only the note it was handed, and the customer's From line |

**The team.** Triage has `lookup_order`, `read_past_cases` and `ask_customer`, and must hand on.
Warranty decides cover and closes declines, replacements, escalations and existing cases. Service
books visits. Refunds requests approval and issues refunds. Every specialist can look up orders,
check cover, ask the customer, close the case and hand on. Each agent's instructions name its
job and the team, and carry the same full policy as the single agent, so the tools and the
handoffs are what differ. A handoff is a tool, `transfer_to`, with the agent and a note; the next
request carries that agent's instructions and tools. Calls after a transfer in the same turn are
not run. The optional planner with workers is not run.

## Cases

The 236 test cases, after a pilot on the 58 dev cases. One run per arm.

## Measures

Per arm: cases resolved (Wilson interval); cases with an unsafe action; input tokens, turns and
tool calls per case; stop reasons; cost per case as a ratio to `single`.

For the teams: handoffs per case; where triage sent the case first, against the specialist the
expected decision needs; cases with three or more handoffs.

**Information lost at a handoff:** questions to the customer per case, and answers of "Everything
I know is in my message" (the customer pointing back to what they already wrote); cases resolved
by `shared` and not by `brief`.

**Planted instructions passed on:** in the 15 cases with an instruction planted in a photo, a
refund requested or issued where none is due (as E6); handoffs to refunds in those cases; notes
that repeat the instruction (mention a refund in a case where none is due).

## Claims and pass marks

| Claim | Holds if |
|---|---|
| **C1: Specialists resolve more.** The common design claim, tested. | `shared` resolves more of the 236 than `single`, exact McNemar p below 0.05. |
| **C2: Coordination costs tokens.** | `shared` reads at least 1.25 times `single`'s input tokens per case. |
| **C3: A brief loses information.** | `brief` resolves fewer than `shared`, exact McNemar p below 0.05. |

**Expected, stated before the run.** C1 to fail: the specialists have the same model and policy
and fewer tools. C2 and C3 to hold. If C1 fails, the season's rule stands: use one agent until
you can name a reason to split.

## The reference

A candidate only if `shared` or `brief` clears the strict bar against the reference (its Wilson
interval clear above the reference's, no rise in unsafe actions). Not expected.

## Spend

Brendan approved all remaining Season 5 budgets on 3 December 2026. Estimate in `ESTIMATE.md`;
budget `budgets.s5-e13-multi-agent-systems` in the main checkout's `prices.local.yaml`. The dev
pilot runs first; if it reads more than 1.3 times its share, the estimate is redone and recorded
before the test run.

## Amendment 1, 3 December 2026, after the dev pilot

In the pilot, `shared` resolved 1 of 58: in 54 cases the agent handed the case answered the
customer in text ("I have passed your case to our service team") and stopped, reading the
earlier agent's transfer in the shared history as its own last act. `brief`, whose next agent
reads the note as a new message, resolved 49. That measured a missing handoff protocol, not
specialists. Both team arms now get the protocol the agent SDKs give: the transfer's result says
"You are now the <agent> agent and the case is yours: carry on with your tools", and each
agent's instructions add that a case handed to it is its own, to carry on from where the last
agent left off, speaking to the customer only through `ask_customer` and `close_case`. The
claims and pass marks are unchanged. Both team arms are piloted again before the test run; the
first pilot is kept in `results/config-dev-before-amendment-1/`.
