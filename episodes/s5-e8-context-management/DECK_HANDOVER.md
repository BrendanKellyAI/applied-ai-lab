# S5 E8 deck handover: Context management for long tasks

For the content agent. An experiment: the Season 5 agent on long cases (one customer, four to
six appliances), with four ways of keeping its history, on 28 cases and 140 appliances.

## Sources of truth

- `episodes/s5-e8-context-management/README.md` and `PREREGISTRATION.md` (with amendment 1,
  made after the first dev pilot and before the test run), `ESTIMATE.md`.
- `results/analysis.json` (per arm: cases resolved with Wilson intervals; `context`:
  appliances right with Wilson intervals, by place in the message, input tokens a case, facts
  lost, re-reads, stop reasons, compactions, reference reads by section, truncated turns; cost
  ratios to `full`; `tests`: C1 to C3 and the paired comparisons) and `results/claims.json`.
- Charts: `results/charts/s5-e8-context-management-{appliances,by-position,tokens,cost,cost-billed}-slide.svg`.
- Replays: `results/replays/replay-LT-29.md`, `replay-LT-04.md`, `replay-LT-16.md`.
- Code: `src/lab/agent/context.py`, `facts_lost.py`.

Branch `s5`.

## Names

| | Value |
|---|---|
| Episode code | S5 E8 |
| Title | Context management for long tasks |
| Hub slug | `context-management` |
| Deck file | `bk-s5-e8-context-management-v1.pdf` |
| Hub format | `explainer` |

## The argument

A long task means a long history, resent every turn. What should the agent keep?

- **Three ways to shorten it:** drop the oldest steps, rewrite them into a scratchpad, load the
  policy only when needed.
- **Keeping everything won:** 100 of 140 appliances right; dropping steps 93; the scratchpad
  73; the scratchpad with the policy on demand 44.
- **Caching is why it was also cheapest.** The full history never changes at the start, so 89%
  of it was billed at the cached rate. Every shortcut changed the start and lost that.
- **The scratchpad failed like software:** refused by a moderation filter, cut off at its
  length limit, or taken as the end of the job.
- **Dropping steps failed quietly:** every case closed, but twice as many decisions went against
  a warranty check the agent could no longer see.

## Scoreboard slide

No change. E8 runs the long cases, not the 236 test cases the reference is measured on, so no
arm is a candidate. The reference is still E1's agent, 207 of 236 cases resolved (83% to 91%).

## Teach before results

**Refresher:** the context window, and lost in the middle (S1). Say plainly that these cases
are long in steps, not in tokens: the longest history was about 2,700 tokens, far inside the
window. E8 is about cost and what is lost when you shorten on purpose.

| Way | What the agent sees | What it costs |
|---|---|---|
| Keep everything | Every call and result so far | Grows every turn; cached |
| Drop the oldest | The newest steps that fit, and a note saying how many were removed | Flat; less cached |
| Compact | A scratchpad an extra call wrote | One more call; less cached |
| Load on demand | Only what it asks for, with a tool | A tool call for every piece |

**Terms to define:** context window, prompt caching, truncation, compaction (scratchpad),
progressive disclosure (loading reference material on demand, as skills do).

## Setup before results

| Arm | History | Policy |
|---|---|---|
| Full history | Everything, every turn (the reference agent) | In the instructions |
| Oldest steps dropped | Past 1,800 tokens, the oldest steps go | In the instructions |
| Scratchpad | Past 1,800 tokens, one call rewrites it all into notes | In the instructions |
| Scratchpad, policy on demand | As the scratchpad | Rules only; the rest read with a tool |

All `gpt-6-luna`, reasoning off.

**Amendment 1, worth a line on a slide:** the first budget (1,500) was set on a stand-in agent
that calls one tool a turn. The real agent calls four or five at once, so it compacted before
deciding anything, then repeated every lookup. The pilot caught it before any test call.

## One case stepped through

**LT-29, six appliances.**

| | Full history | Scratchpad, policy on demand |
|---|---|---|
| Turns 0 to 1 | Looks up orders, warranties, past cases | The same, and reads the policy sections |
| Turn 2 | Carries on | The scratchpad is written, and cut off mid-sentence at appliance 3 |
| Then | Closes all six; 5 right | "I can't safely continue the case from this incomplete note"; 0 right |

## Evidence

| Figure | What it measures | Source |
|---|---|---|
| 100, 93, 73, 44 of 140 | Appliances right: full, truncate, scratchpad, on demand | `arms.<arm>.context.appliances` |
| 7, 7, 4, 6 of 28 | Cases resolved | `arms.<arm>.resolved` |
| 0.86 (mark 0.8); 73 against 100 | C1: scratchpad's tokens against full's; appliances | `claims.json`, C1 |
| 12 against 32; p 0.004 | C2: right only with scratchpad, only with truncate | `claims.json`, C2 |
| 1.18 (mark 0.85); 44 against 73 | C3: on demand against scratchpad | `claims.json`, C3 |
| 89%, 81%, 76%, 75% | Input billed at the cached rate | `arms.<arm>.billed.cached_input_share` |
| 4 and 10 cases | Compaction refused by the moderation filter | `arms.<arm>.context.stop_reasons` |
| 8 of 24; 19 of 40 | Scratchpads cut off at 900 tokens | README, "Where the scratchpad went wrong" |
| 9, 20, 5, 3 | Facts lost (a decision against an earlier check) | `arms.<arm>.context.facts_lost` |
| About 19 a case | Policy sections read on demand | `arms.compact-ref.context.reference_reads_per_case` |
| 23 and 15 of 28 | Full history: first and last appliance right | `arms.full.context.by_position` |

## Cost

Ratios only, the full history's cost per case as 1.

| | Full | Truncate | Scratchpad | On demand |
|---|---|---|---|---|
| Every input token at the full rate | 1 | 0.82 | 0.96 | 1.22 |
| As billed | 1 | 1.10 | 1.55 | 2.20 |

## Slide ideas

1. **A long case.** One customer, six appliances, each needing five steps.
2. **The context window, refreshed,** and why "long" here is long in steps, not in tokens.
3. **Four ways to keep the history,** the table above.
4. **Prediction.** "Which arm gets the most appliances right, and which costs least?"
5. **Reveal.** `appliances` chart: keeping everything wins.
6. **The cost twist.** `cost` and `cost-billed` charts side by side: cheaper with nothing
   cached, dearer as billed.
7. **How a scratchpad fails.** Refused, cut off, mistaken for the end: LT-29, LT-04, LT-16.
8. **How dropping fails.** Decisions against a check the agent can no longer see.
9. **The last appliance.** `by-position` chart: the last is right least often, in every arm.
10. **The rule.**
11. **Series map** (last slide), E8 marked.

## For leaders

**Ask your team:** "When our agent's context gets long, what do we throw away, and who checked
that the agent did not need it?"

## Decision rule (proposed)

**"Keep the whole history until it no longer fits or no longer caches. Before you compact,
measure what compaction costs and what it loses, on your agent and your cases, not on a
stand-in."**

The handover's rule was to compact and keep lessons; E8 found that at these lengths compaction
cost more and lost more, so the rule now says to measure first.

## Next

E9, The agent harness: enforcing rules in code, not prompts.

## Careful with

- **Do not say compaction does not work.** It failed here, at this budget, with a 900-token
  limit and this prompt, on histories far inside the window. Say what failed and why.
- **Do not say this shows lost in the middle.** The histories were short; the last appliance
  falls because the agent gets to it last.
- **The moderation refusals are the provider's,** and ended 14 of 112 case runs. Another
  provider might not refuse them.
- **The budget was changed after the first pilot** (amendment 1), on dev, before any test call.
- **Full history resolved only 7 of 28 cases.** Long cases are hard for this agent whatever its
  context; the comparison is between arms.

## From practice

_Brendan to add one anonymised line from his own practice._
