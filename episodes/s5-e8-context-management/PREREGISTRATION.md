# S5 E8 pre-registration: context management for long tasks

Written 1 December 2026, before any model call for this episode. Later changes go in a dated
amendment at the end.

## Question

When one case takes many steps, the agent's history grows with every tool call, and every turn
sends it all again. What should the agent keep of its own history, and where should the policy
live: dropped when it gets long, rewritten into a scratchpad, or kept in full? Does loading
policy sections only when needed cut the cost without losing cases?

## The cases

The frozen long cases (`datasets/halvard-cases/cases/long-{test,dev}.jsonl`): one customer
writing about four to six appliances at once, each needing its own lookup, cover check, past
cases, action and close. Test: 28 cases, 140 appliances. Dev: 9 cases, 44 appliances.

**How long "long" is here.** In the dry run the oracle's history after the customer's message
ends at about 3,500 tokens, and its last request at about 6,500 with the instructions and
tools. That is far inside the model's context window, so this episode cannot show an agent
losing facts because the window is full ("lost in the middle"); it tests what each way of
keeping history costs and loses at a budget chosen to make it bite.

## Arms

All `gpt-6-luna`, reasoning off, the reference agent's tools and settings
(`season5/reference.yaml`) with the long-case caps (40 turns, 60 tool calls, 600,000 input
tokens). Only the history and the policy's place change (`src/lab/agent/context.py`).

| Arm | History | Policy |
|---|---|---|
| `full` | Every turn sent again, every turn. The reference agent. | In the instructions |
| `truncate` | Once the history after the customer's message passes the budget, the oldest steps (a call with its results) are dropped until it fits; the message says how many were removed. | In the instructions |
| `compact` | Once it passes the same budget, one call (no tools) rewrites everything so far into a scratchpad: per appliance, what the tools showed, what was done with its ids, and what is left, plus lessons from anything that went wrong. The history becomes the customer's message with the scratchpad below. | In the instructions |
| `compact-ref` | As `compact`. | Only the header and the rules in order; the other sections (cover months, prices, approval limit and so on) read with a `read_reference` tool. |

**The budget:** 1,500 tokens of history after the customer's message, counted roughly (four
characters a token), the same for `truncate`, `compact` and `compact-ref`. In the dry run this
is passed about a third of the way through a case, so each case compacts or truncates two or
three times. It was set from the dry run, before any model call, and is not tuned.

## Cases

- **Pilot:** the 9 long dev cases (`config-dev.yaml`), every arm once. Nothing is tuned on it;
  it checks that the arms run, and the token estimate.
- **Full run:** the 28 long test cases (`config.yaml`), every arm once.

## Measures

- **Appliances right:** an appliance is right when the scorer finds no problem with it
  (`src/lab/agent/score.py`). The claims are on the 140 test appliances, paired by appliance.
- **Cases resolved:** every appliance right, with Wilson intervals.
- **Input tokens a case:** every call, the compaction calls included.
- **Facts lost** (`src/lab/agent/facts_lost.py`): an action that contradicts what a tool told
  the agent earlier in the case about that appliance: declined as out of cover when the
  warranty check said in cover; a repair booked when it said out of cover, or recalled; an
  action on an appliance already closed.
- **Re-reads:** a read tool called again with the same arguments.
- **By position:** appliances right by their place in the customer's message (first, middle,
  last).
- **Use:** compactions and truncations a case; `read_reference` calls and which sections.

## Claims and pass marks

- **C1, compaction cuts the cost without losing work.** `compact` reads no more than 0.8 times
  the input tokens a case that `full` reads (its compaction calls included), and gets no fewer
  of the 140 test appliances right than `full` less 7.
- **C2, dropping history loses what a scratchpad keeps.** `compact` gets more of the 140
  appliances right than `truncate`, exact McNemar test on the paired appliances, p below 0.05.
- **C3, loading the policy on demand cuts the cost further.** `compact-ref` reads no more than
  0.85 times the input tokens a case that `compact` reads, and gets no fewer appliances right
  than `compact` less 7.
- **Reported without a pass mark:** cases resolved with Wilson intervals; `truncate` and
  `compact-ref` against `full` on appliances, exact McNemar, Holm adjusted with C2's test;
  facts lost and re-reads; appliances right by position; stop reasons; compactions and
  reference reads; cost per case and per resolved case as ratios to `full`, both with every
  input token at the full rate and as billed. Rewriting the history changes the start of every
  later request, so prompt caching, which makes `full`'s resent history cheap, helps the other
  arms less; the as-billed ratios show how much.

## The reference

No arm is a candidate: E8 runs the long cases, not the 236 test cases the reference is measured
on.

## Spend

`lab agent estimate` gives the tokens (`ESTIMATE.md`). No call is made before Brendan approves,
and the runs refuse to start without `budgets.s5-e8-context-management`. From the worktree,
every run passes the main checkout's prices, cache and keys (`--prices ../../../prices.local.yaml
--cache-dir ../../../.cache --env-file ../../../.env`).

## Amendment 1, 2 December 2026 (after the first dev pilot, before any test call)

**What the pilot showed.** The budget was set on the dry run, whose oracle calls one tool a
turn. The real agent asks for four or five at once, so its history passes 1,500 rough tokens at
turn 2, straight after the warranty checks and before any decision. `compact` then compacted
about twice a case, and after each compaction the agent repeated every lookup (15 re-reads a
case) and lost facts (repairs booked on recalled appliances). On the 44 dev appliances: `full`
38, `truncate` 29, `compact` 17, `compact-ref` 0 (it read about 22 policy sections a case and
hit the tool-call cap in 5 cases). Four compaction calls were refused by the provider's
moderation filter (3 in `compact-ref`, 1 in `compact`); those cases end as "rejected", as in
E3 and E4. The pilot is kept in `results/config-dev-pilot1/`.

**Two changes, for every arm that compacts or truncates:**

1. **The budget is 1,800 rough tokens, not 1,500.** In the pilot's `full` runs the history
   reaches about 1,500 once the lookups are done and grows about 80 a turn after that, ending
   between 1,500 and 2,700. At 1,800 the budget is passed after the lookups, once, in about six
   of the nine dev cases. (3,000 was first proposed, in billed tokens; on the agent's own rough
   count it is never reached.)
2. **The scratchpad heading says its steps are done:** "The lookups, checks and actions in it
   are done: do not repeat them; carry on with what is left to do."

The claims, pass marks and measures are unchanged. A second dev pilot (`results/config-dev/`)
checks the change before the test run; nothing else is tuned on it. The pilot read 1.06 M input
tokens, about half its estimate, so the test run's estimate stands.
