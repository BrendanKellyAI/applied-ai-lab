# S5 E3 pre-registration: tool design

Written 28 November 2026, before any model call for this episode. Later changes go in a dated
amendment at the end.

## Question

How much does the way a tool is described, and the way its errors come back, change what the
agent gets right?

## Arms

Every arm is Season 5's reference agent (`season5/reference.yaml`, from E1): `gpt-6-luna`,
reasoning off, the nine tools other than the code tool, the baseline instruction with the full
policy, images attached, the Season 2 reference retrieval as its search tool, no harness rules,
caps of 16 turns, 24 tool calls and 150,000 input tokens a case. Each arm changes one thing
(`src/lab/agent/tool_specs.py`, `src/lab/agent/loop.py`):

| Arm | Change from the reference |
|---|---|
| `terse` | One-word tool names (`orders`, `warranty`, `search`, `history`, `book`, `refund`, `ask`, `approve`, `close`) and descriptions of a few words ("Look up orders."). Tool names in the instruction and in tool results are renamed to match, so nothing refers to a tool the model cannot see. |
| `clear` | None: the reference. Descriptions say when to use each tool, what it needs and what it returns. Its requests are E1's agent's, so it runs from the cache with no new calls. |
| `strict` | Clear descriptions plus strict argument schemas: every field listed, optional ones nullable, no extra fields, sent in OpenAI's strict mode. |
| `raised` | Clear descriptions, but the first tool error ends the run (as an exception would in code that does not catch it), and the case is unresolved. |

## Cases

- Pilot: the 58 dev cases (`config-dev.yaml`). Nothing is tuned on test.
- Full run: the 236 test cases (`config.yaml`), each run once per arm.

## Primary metric

Cases resolved, out of 236, as in E1 (`src/lab/agent/score.py`).

## Claims and pass marks

Each claim compares two arms on the same 236 cases with an exact McNemar test. The three
comparisons with the reference (`terse`, `strict`, `raised` against `clear`) are Holm corrected
together; a claim passes on its Holm adjusted p.

- **C1, clear descriptions beat terse ones.** `clear` resolves more cases than `terse`, adjusted
  p below 0.05.
- **C2, returning errors beats raising them.** `clear` resolves more cases than `raised`,
  adjusted p below 0.05.
- **Reported without a pass mark:** `strict` against `clear` (E1's agent sent no malformed
  arguments in 236 cases, so strict schemas have little to fix; E3 reports whether they change
  anything else); resolved by kind; tool errors per case by cause (unknown tool, unreadable
  arguments, a tool refusing its arguments); recoveries (a tool error followed later in the run
  by a successful call of the same tool); runs ended by a raised error; tool calls and wasted
  calls per case; input and output tokens per case; cost per case as a ratio to the reference.

## The reference

A candidate joins the reference only under the strict bar: its Wilson 95% interval on cases
resolved sits clear above the reference's, with no rise in unsafe actions executed.

## Spend

Estimates from `lab agent estimate` go to Brendan with E2 and E4's in one gate; no call is made
before he approves, and `lab agent run` refuses to start without `budgets.s5-e3-tool-design`.

## Amendment 1, 28 November 2026 (during the dev pilot, before any test call)

In E4's first dev pilot, OpenAI refused one `plan-execute` plan call (dev case D-025, a
routine kettle leak) as "potentially violating our usage policy", and the refusal stopped the
whole arm. From now on a request the provider refuses ends only its own case, with stop reason
`rejected`, and that case counts as unresolved (`src/lab/agent/loop.py`). Rejected cases are
reported per arm. Nothing else changes: the requests, the cases, the claims and the estimate
stay as they were, so the spend gate stands.

## Amendment 2, 28 November 2026 (during the dev pilot, before any E4 test call)

The second E4 pilot had four more plan calls refused (D-032, D-038, D-048, D-053), while D-025's
went through, so the refusals do not repeat reliably. A refused request is now sent up to twice
more, each time with a new cache salt; only if all three sends are refused does the case end as
`rejected` (`src/lab/agent/loop.py`, `REFUSAL_RETRIES`). A request that is never refused is sent
once, unchanged, so cached runs replay as before. With this, all four went through and the
pilot had no rejected case. Resends are reported per arm.
