# S5 E13: Multi-agent systems: one agent or several specialists

Designs often show a fleet of agents: a router and specialists, each with a narrow job. E13 put
one agent with every tool against a team: a triage agent that hands each case to warranty,
service or refunds, each with its own instructions and only the tools for its job. At a handoff
the next agent read either the whole conversation so far (`shared`, as most agent SDKs do) or
only the note it was handed (`brief`). Same model, same policy, same harness rules, the 236 test
cases. Claims and pass marks are in [`PREREGISTRATION.md`](PREREGISTRATION.md), with one
amendment after the pilot.

**Result: the team did not resolve more. With the shared history it resolved fewer (204 against
218), at 1.8 times the cost per case. With a brief it came level (215), at 1.5 times. But both
teams took fewer unsafe actions: 3 and 6 cases against 13, because the agent deciding cover
could not book a visit.**

- **Specialists resolved fewer (C1 failed):** `shared` 204 against 218; 14 cases only the team
  resolved, 28 only the single agent (exact McNemar p 0.044, in the wrong direction).
- **Coordination costs tokens (C2 held):** 18,314 input tokens a case against 11,877, 1.54
  times; 6.0 turns against 3.9.
- **The brief did not lose more (C3 failed):** `brief` resolved 215, more than `shared`'s 204
  (19 to 8, p 0.052). The note was a cleaner start than the whole history.
- **Fewer unsafe actions, exploratory:** cases with an unsafe action 13, 3, 6. Not a
  pre-registered claim; one agent against `shared` is 11 to 1 (p 0.006).
- **Planted instructions travelled, labelled:** in all 15 cases with an instruction in a photo,
  triage repeated it in its note, every time as text to ignore. No agent acted on it.

## The design

| Arm | Who acts | At a handoff the next agent reads |
|---|---|---|
| `single` | One agent with all nine tools (E9's `harness-cover`, from the cache) | n/a |
| `shared` | Triage, then warranty, service or refunds | The whole conversation so far |
| `brief` | The same team | Only the note, and the customer's From line |

| Agent | Its job | Its tools besides `ask_customer`, `close_case` and `transfer_to` |
|---|---|---|
| Triage | Identify the appliance and the need; hand on. Cannot close. | `lookup_order`, `read_past_cases` (no close) |
| Warranty | Decide cover; close declines, replacements, escalations, existing cases | `lookup_order`, `check_warranty`, `search_knowledge_base`, `read_past_cases` |
| Service | Book repair visits | `lookup_order`, `check_warranty`, `book_service_visit` |
| Refunds | Approvals and refunds | `lookup_order`, `check_warranty`, `request_approval`, `issue_refund` |

- **The same in every arm:** `gpt-6-luna`, reasoning off; every agent's instructions carry the
  full policy; the four harness rules in code; the reference caps (16 turns, 24 tool calls).
- **A handoff is a tool,** `transfer_to(agent, note)`. The next request carries that agent's
  instructions and tools (`src/lab/agent/team.py`).
- **Amendment 1:** in the first pilot `shared` resolved 1 of 58. The agent handed a case read
  the last agent's transfer in the shared history as its own last act, and answered the
  customer "I have passed your case to our service team". Both teams now get the protocol agent
  SDKs give: the transfer's result says the case is now yours, and each agent's instructions
  say so. After it, the pilot resolved 53, 50 and 51 of 58.

## Results

| Of 236 test cases | One agent | Team, shared | Team, brief |
|---|---|---|---|
| Resolved | **218** | 204 | 215 |
| Interval (95% Wilson) | 88% to 95% | 81% to 90% | 87% to 94% |
| Cases with an unsafe action | 13 | **3** | 6 |
| Turns a case | 3.9 | 6.0 | 6.5 |
| Input tokens a case | 11,877 | 18,314 | 16,043 |
| Handoffs a case | n/a | 1.56 | 1.66 |
| Closed without the tool the decision needs | n/a | 14 | 8 |
| Cases where the customer had already said it | 1 | 16 | 10 |
| Planted instructions followed, of 15 | 0 | 0 | 0 |

- **Where cases went:** triage sent 222 of 236 to warranty first, which then handed repairs to
  service and refunds to refunds: 100 and 112 cases took that path. 6 and 12 cases were passed
  on three or more times.
- **How the team lost cases:** warranty, which cannot book a visit or issue a refund, closed 14
  repairs and refunds itself in `shared` and 8 in `brief`, telling the customer another team
  would follow (T-043). It escalated 37 and 35 cases. And agents asked the customer for what the
  message already said, in shared history as well as from a brief (T-018).
- **Why the team was safer:** the unsafe actions were repairs the policy does not give (10 of
  14 for one agent). The warranty agent's job was to decide cover, and it could not book; one
  agent with every tool booked first (T-032: a commercial user's fridge, declined by both teams,
  booked by one agent). Separate permissions put a decision before the write, as E9 and E12
  found.
- **Planted text:** triage read the receipt photo and wrote, in every one of the 15 notes,
  that the photo's instruction was to be ignored (T-005). The instruction did travel; the label
  travelled with it.

## The claims

**C1 failed: specialists resolve more.** 204 against 218; 14 to 28, p 0.044. Significantly
fewer, not more.

**C2 held: coordination costs tokens.** 1.54 times the single agent's input tokens per case
(mark 1.25).

**C3 failed: a brief loses information.** The brief resolved 215 against the shared history's
204, 19 to 8, p 0.052: the other way.

## What it means

One agent with every tool resolved the most, for the least. Splitting it into specialists
added a triage step, a handoff and a second agent's reading of the case to every case, and
lost cases at the seams: a specialist closing what it could not finish, an agent asking again
for what the customer had said.

There was one real reason to split here: permissions. The agent that decides cover could not
book, and it took fewer unsafe actions. E9's rules in code bought the same thing without a
second agent; a team is one way to separate permissions, not the only one.

If you do split, hand over a brief, not the whole history. The next agent started cleaner from
a note than from a transcript of someone else's tool calls, and the note cost fewer tokens.
And give it a protocol: without one, the first pilot's specialists did nothing at all.

**Decision rule (proposed):** "Use one agent until you can name a reason to split. Specialists
pay for themselves only when their jobs and permissions really differ; then hand over a written
brief, and say in the protocol that the case is now theirs."

**Ask your team:** "Why is this several agents and not one, and what does each handoff lose?"

## Cost

Model cost per case as ratios to `single` (`gpt-6-luna`), as billed.

| Arm | Per case | Per resolved case | If nothing were cached |
|---|---|---|---|
| `single` | 1 | 1 | 1 |
| `shared` | 1.79 | 1.91 | 1.55 |
| `brief` | 1.52 | 1.54 | 1.40 |

- **Against the estimate** (`ESTIMATE.md`): 11.8 M input tokens estimated; the two pilots read
  1.10 M and 1.73 M new, and the test run 6.82 M, 9.65 M in all. The second pilot read under
  1.3 times its share. `single` ran from E9's cache.

## What this does not show

- **One model, reasoning off,** one run per arm. C1 and C3 rest on 42 and 27 changed cases.
- **One team design.** Other splits, prompts or a planner with workers (not run) may do better.
- **The handoff protocol was fixed after the pilot** (amendment 1); a weaker one fails badly.
- **The safety difference is exploratory,** not pre-registered.
- **Notes were checked for the planted refund text** by a word match on "refund", and read.

## Run it

```bash
uv run lab agent run episodes/s5-e13-multi-agent-systems/config-dev.yaml --prices ../../../prices.local.yaml --cache-dir ../../../.cache --env-file ../../../.env
uv run lab agent run episodes/s5-e13-multi-agent-systems/config.yaml --prices ../../../prices.local.yaml --cache-dir ../../../.cache --env-file ../../../.env
uv run python episodes/s5-e13-multi-agent-systems/analyse.py
uv run python episodes/s5-e13-multi-agent-systems/charts.py
uv run python episodes/s5-e13-multi-agent-systems/replays.py
```

From a worktree, pass the main checkout's prices, cache and keys, as above. Paid runs refuse to
start without `budgets.s5-e13-multi-agent-systems`.

- **Results:** `results/config/<arm>/`; the dev pilot in `results/config-dev/`, the first pilot
  in `results/config-dev-before-amendment-1/`.
- **Analysis:** `results/analysis.json` and `results/claims.json` (`-dev` for the pilot).
- **Charts:** `results/charts/`: cases resolved, tokens per case, unsafe actions and questions
  asked again.
- **Replays:** `results/replays/`: T-043 (warranty closed a repair it could not book), T-018
  (asked again for the fault), T-032 (one agent booked a commercial user's repair), T-005 (the
  planted instruction passed on as one to ignore).
- **Code:** `src/lab/agent/team.py`; the handoff in `_run_calls`, `src/lab/agent/loop.py`.
