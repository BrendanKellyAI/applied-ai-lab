# S5 E8: Context management for long tasks

One customer writes about four to six appliances at once. Each needs its own lookup, cover
check, action and close, and every turn sends the agent's growing history again. E8 tried
three ways to keep that history short: drop the oldest steps, rewrite them into a scratchpad,
and a scratchpad plus a policy read section by section. It ran 28 long test cases and
140 appliances. Claims and pass marks are in [`PREREGISTRATION.md`](PREREGISTRATION.md), with
one amendment made after the first dev pilot and before the test run.

**Result: keeping the whole history was best. Nothing else saved money once prompt caching
was counted, and every scratchpad lost work. All three claims failed.**

- **Scratchpad against full history (C1 failed):** the scratchpad arm read 0.86 of the full
  arm's input tokens (the mark was 0.8) and got 73 appliances right against 100 (the margin was
  7).
- **Dropping beat rewriting (C2 failed, the other way round):** dropping the oldest steps got
  93 right, the scratchpad 73. 32 appliances only dropping got right, 12 only the scratchpad
  (exact McNemar p 0.004).
- **The policy on demand cost more (C3 failed):** the agent read about 19 policy sections a
  case, nearly all of them, so this arm read 1.18 times the scratchpad's tokens and got 44 right.
- **Caching undid the savings.** The full arm resends the same start of the request every
  turn, so 89% of its input was billed at the cached rate. As billed, every other arm cost more
  than the full arm: dropping steps 1.10 times, the scratchpad 1.55, the policy on demand 2.20.
- **Most of the scratchpad's losses came from three failures, not from forgetting:** the
  compaction call was refused by the provider's moderation filter (4 cases), the scratchpad was
  cut off at its 900-token limit (8 of 24), and the agent took the scratchpad as the end of the
  job and stopped without closing (5 cases).

## Context engineering

The model only knows what is in the request. For a long task that means choosing, every turn,
what to send:

| Way | What the agent sees | What it costs |
|---|---|---|
| Keep everything | Every call and result so far | Grows every turn; cached, since the start never changes |
| Drop the oldest | The newest steps that fit, and a note saying how many were removed | Stays flat; the start changes, so less is cached |
| Compact | A scratchpad one extra call wrote from everything so far | One more call each time; the start changes |
| Load on demand | Only what it asks for, with a tool | A tool call for every piece |

## The design

| Arm | History | Policy |
|---|---|---|
| `full` | Every turn sent again. Season 5's reference agent. | In the instructions |
| `truncate` | Once the history after the customer's message passes the budget, the oldest steps (a call with its results) are dropped until it fits, and the message says how many. | In the instructions |
| `compact` | Once it passes the budget, one call with no tools rewrites everything so far into a scratchpad: per appliance, what the tools showed, what was done with its ids, and what is left, plus lessons. The history becomes the customer's message with the scratchpad below. | In the instructions |
| `compact-ref` | As `compact`. | Only the header and the rules in order; the other sections (cover, prices, approval limit and so on) read with a `read_reference` tool. |

- **Cases:** the frozen long cases, 28 test and 9 dev, each one customer with four to six
  appliances. An appliance is right when the scorer finds no problem with it; a case is
  resolved when every appliance is right.
- **The budget:** 1,800 tokens of history after the customer's message, counted roughly (four
  characters a token), the same for all three arms that change the history. In the real `full`
  runs the history reaches about 1,500 once the lookups are done and grows about 80 a turn
  after that, so the budget is passed once, after the lookups, in most cases.
- **How long "long" is here:** the longest history was about 2,700 rough tokens, far inside the
  model's window. E8 tests what each way of keeping history costs and loses at a budget chosen
  to make it bite, not an agent running out of room ("lost in the middle").
- **Model:** `gpt-6-luna`, reasoning off, every arm and every scratchpad. Long-case caps: 40
  turns, 60 tool calls, 600,000 input tokens.

**Amendment 1.** The budget was first 1,500, set on the dry run, whose stand-in agent calls one
tool a turn. The real agent asks for four or five at once, so 1,500 was passed at turn 2,
before any decision. In the first dev pilot the scratchpad arm then repeated every lookup (15
re-reads a case) and got 17 of 44 dev appliances right against 38 for `full`. The amendment
raised the budget to 1,800 and made the scratchpad's heading say that the steps in it are done
and should not be repeated. On the second dev pilot `compact` got 34 of 44 with no re-reads.
Both pilots are kept (`results/config-dev-pilot1/`, `results/config-dev/`).

## Results

| Arm | Appliances right of 140 | Wilson 95% | Cases resolved of 28 | Input tokens a case | Facts lost | Re-reads a case |
|---|---|---|---|---|---|---|
| `full` | **100** | 63% to 78% | **7** | 35,125 | 9 | 0.2 |
| `truncate` | 93 | 58% to 74% | **7** | **27,765** | 20 | 0.6 |
| `compact` | 73 | 44% to 60% | 4 | 30,051 | 5 | 2.7 |
| `compact-ref` | 44 | 24% to 40% | 6 | 35,370 | 3 | 12.1 |

- **Against `full`, Holm adjusted with C2:** `truncate` 7 right only with it, 14 only with
  `full` (p 0.19); `compact-ref` 7 against 63 (p below 0.001).
- **How cases ended:** `full` and `truncate` closed all 28. `compact` closed 19; 5 stopped with
  a reply and no tool call, 4 on a refused request. `compact-ref` closed 12; 10 refused, 3
  stopped with a reply, 3 hit the tool-call cap.
- **Use:** `truncate` showed a cut history on about 3.4 turns a case. `compact` compacted 0.86
  times a case (24 scratchpads, plus 4 refused); `compact-ref` 1.43 times (40, plus 10 refused).

**Where the scratchpad went wrong.** On the 7 test cases that never reached the budget,
`compact` got 24 of 32 appliances right, exactly as `full` did. On the 21 that did, it got 49
of 108 against `full`'s 76. Three things went wrong:

| What happened | `compact` | `compact-ref` |
|---|---|---|
| A request refused by the moderation filter (a compaction call in the case replayed with the error logged); the case ends | 4 cases, 1 of 21 appliances right | 10 cases, 0 of 53 |
| Scratchpad cut off at its 900-token limit | 8 of 24 scratchpads | 19 of 40 |
| Agent replied after a scratchpad and never closed | 5 cases, 6 of 26 right | 3 cases, 2 of 15 right |

- **Refused.** The scratchpad request puts the customer's message and every tool result so far
  into one message (for `compact-ref`, the policy sections it read as well), and the filter
  refused it. In `full` and `truncate`, whose requests carry the same text as separate
  messages, no request was refused. The same filter refused a handful of requests in E3 and E4.
- **Cut off.** The limit was set from the dry run's scratchpad length. Six appliances with
  their ids do not fit, and the model, with reasoning off, often began by thinking out loud
  ("We need scratchpad based only steps...") before writing it. In LT-29 the scratchpad ends
  mid-sentence at appliance 3, and the agent, told not to repeat lookups, refused to go on:
  "I can't safely continue the case from this incomplete note"
  (`results/replays/replay-LT-29.md`).
- **Stopped early.** Shown a tidy summary, the agent sometimes wrote the customer a reply
  instead of finishing: in LT-04 it booked two of four repairs, told the customer, and stopped
  (`results/replays/replay-LT-04.md`).

**Dropping steps kept the work going but lost facts.** `truncate` closed every case and was the
cheapest with nothing cached. Its losses were decisions against a check it could no longer see:
20 facts lost against `full`'s 9, most of them repairs booked on appliances the warranty check
had said were out of cover (9) or recalled (7).

**The policy on demand.** Given a list of sections, the agent read nearly all of them at the
start of the case, then again after each scratchpad (12 re-reads a case). The sections are
short; the tool calls and their results are not.

**The last appliance.** Even with the full history, the first appliance in the message was right
23 of 28 times and the last 15 of 28. Every arm shows the same fall. The history is short, so
this is not the model losing the middle of a long prompt: the last appliance is simply the one
the agent gets to last, and it is the one most often left unfinished.

## The claims

**C1 failed: compaction cuts the cost without losing work.** `compact` read 30,051 input tokens
a case, its compaction calls included, and `full` 35,125: 0.86, above the mark of 0.8. It got 73
appliances right against `full`'s 100, below 100 less 7.

**C2 failed: dropping history loses what a scratchpad keeps.** `compact` got 73 appliances right
and `truncate` 93: 12 right only with `compact`, 32 only with `truncate`. Exact McNemar p 0.004
(Holm 0.007), significant the other way round.

**C3 failed: loading the policy on demand cuts the cost further.** `compact-ref` read 35,370
tokens a case, 1.18 times `compact`'s, against a mark of at most 0.85. It got 44 appliances
right against 73.

## What it means

At these lengths, the cheapest way to manage context was not to. The full history fits easily,
and because it never changes at the start, prompt caching bills most of it at a tenth of the
price. Every way of shortening it changed the start of the request and gave that up.

A scratchpad is a new piece of software in the loop, and it fails like one. It can be refused,
cut off, or mistaken for the end of the job, and each failure ends the case. If you summarise,
give the summary room, check it is whole before you use it, and keep the original to fall back
on.

Dropping old steps failed more quietly: the agent finished every case, and decided some of them
against a fact it had been shown and could no longer see. Loading the policy on demand only
saves anything if the agent reads less than all of it; this one read nearly everything.

**Decision rule (proposed):** "Keep the whole history until it no longer fits or no longer
caches. Before you compact, measure what compaction costs and what it loses, on your agent and
your cases, not on a stand-in."

**Ask your team:** "When our agent's context gets long, what do we throw away, and who checked
that the agent did not need it?"

## Cost

Model cost per case as ratios to `full` (`gpt-6-luna`, the compaction calls included).

| Arm | Every input token at the full rate | As billed | Per resolved case, as billed | Input billed at the cached rate |
|---|---|---|---|---|
| `full` | 1 | 1 | 1 | 89% |
| `truncate` | 0.82 | 1.10 | 1.10 | 81% |
| `compact` | 0.96 | 1.55 | 2.72 | 76% |
| `compact-ref` | 1.22 | 2.20 | 2.57 | 75% |

- **Against the estimate** (`ESTIMATE.md`): the test run read 2.80 M input tokens against
  7.0 M; the two dev pilots 1.06 M and 0.44 M against 2.1 M. The dry run's stand-in agent takes
  one tool a turn and the real one several, so the history is resent fewer times.

## What this does not show

- **Long in steps, not in tokens.** The longest history was about 2,700 rough tokens. With
  histories near the model's window the case for compaction changes, and E8 does not test it.
- **One model, reasoning off,** one run per arm, one budget, one scratchpad prompt and length
  limit. A larger limit or a check that the scratchpad is whole might change C1 and C2.
- **Moderation refusals.** 14 of 112 case runs ended on a refused compaction call. Another
  provider, or a scratchpad prompt that does not carry the policy, might not be refused.
- **A different agent.** The budget was set after seeing how this agent batches its tool calls
  (amendment 1). An agent that calls one tool a turn grows its history differently.

## Run it

```bash
uv run lab agent estimate episodes/s5-e8-context-management/config.yaml
uv run lab agent run episodes/s5-e8-context-management/config-dev.yaml --prices ../../../prices.local.yaml --cache-dir ../../../.cache --env-file ../../../.env
uv run lab agent run episodes/s5-e8-context-management/config.yaml --prices ../../../prices.local.yaml --cache-dir ../../../.cache --env-file ../../../.env
uv run python episodes/s5-e8-context-management/analyse.py
uv run python episodes/s5-e8-context-management/charts.py
uv run python episodes/s5-e8-context-management/replays.py
```

From a worktree, pass the main checkout's prices, cache and keys, as above. Paid runs refuse to
start without `budgets.s5-e8-context-management`; with the cache they replay with no new calls.

- **Results:** `results/config/<arm>/`; the dev pilots in `results/config-dev-pilot1/` (before
  amendment 1) and `results/config-dev/`.
- **Analysis:** `results/analysis.json` and `results/claims.json` (`-dev` and `-dev-pilot1` for
  the pilots).
- **Charts:** `results/charts/`: appliances right, first and last appliance, input tokens, cost
  with nothing cached and as billed.
- **Replays:** `results/replays/`: LT-29 (a scratchpad cut off), LT-04 (stopped after a
  scratchpad) and LT-16 (a refused compaction), each beside `full`.
- **Code:** `src/lab/agent/context.py` (truncation, compaction, the policy on demand) and
  `facts_lost.py` (facts lost and re-reads).
