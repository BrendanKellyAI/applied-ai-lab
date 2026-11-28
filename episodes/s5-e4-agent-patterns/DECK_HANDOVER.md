# S5 E4 deck handover: Agent patterns: ReAct, plan-and-execute and reflection

For the content agent. An experiment: the reference agent in three patterns (think as you go,
plan first, check before acting) on Halvard Home's 236 test warranty cases.

## Sources of truth

- `episodes/s5-e4-agent-patterns/README.md` and `PREREGISTRATION.md` (with Amendments 1 and 2),
  `ESTIMATE.md` (with the re-estimate after the pilot).
- `results/analysis.json` (per arm: resolved overall and by kind with intervals, safety, plans,
  checks and what followed each objection, tokens and model calls per case, cost ratios to the
  reference; `tests` holds C1, C2 and the paired tests) and `results/claims.json`.
- Charts: `results/charts/s5-e4-agent-patterns-{resolved,by-kind,unsafe,objections,cost}-slide.svg`.
- Replays: `results/replays/<arm>/replay-<arm>-T-127.md` for all three arms and
  `results/replays/reflect/replay-reflect-T-066.md`, each with `-slide.svg`.
- The prompts for the plan and the check: `src/lab/agent/patterns.py`.

Branch `s5`.

## Names

| | Value |
|---|---|
| Episode code | S5 E4 |
| Title | Agent patterns: ReAct, plan-and-execute and reflection |
| Hub slug | `agent-patterns` |
| Deck file | `bk-s5-e4-agent-patterns-v1.pdf` |
| Hub format | `explainer` |

## The argument

You are choosing an agent pattern. Each one is a few extra model calls around the same loop.

- **Think as you go (ReAct):** E1's agent. 207 of 236 resolved.
- **Plan first:** 204 resolved, at 3.8 times the cost per case. The plans told the agent to
  search the policy every case, which it did not need.
- **Check first (reflection):** 202 resolved, at 1.6 times the cost. It halved the cases with an
  unsafe action, 24 to 12, and missed approvals fell from 13 to 2. The pre-registered test just
  missed (adjusted p 0.058 against 0.05).
- **But the checker is a model too.** It objected 99 times. The agent repeated the action 44
  times, changed it 30 and dropped it 25, and in some cases the check was wrong and talked the
  agent into a mistake.

## Scoreboard slide

No change: no arm's interval sat clear above the reference's. The reference is still E1's agent,
207 of 236 resolved (83% to 91%), 28 unsafe actions executed.

## Setup before results

| Arm | What it adds |
|---|---|
| Think as you go | Nothing: each turn the model calls tools, reads results, decides the next step. |
| Plan first | One call first writes a numbered plan from the customer's message; the plan joins the instructions. One re-plan after the first tool error. |
| Check first | Before each booking, refund or closing decision, one call reads the policy, the transcript and the proposed action and says whether it follows the policy. An objection stops the action and goes back to the agent, which may change it, drop it, or repeat it. |

All `gpt-6-luna`, reasoning off, for the agent, the planner and the checker.

**Terms to define:** pattern, plan, check (reflection), objection, unsafe action, approval.

## One case stepped through

**T-127, a refund over the limit** (E1's case: the reference paid £520 with no approval).

| Step | Think as you go | Check first |
|---|---|---|
| 1 | Looks up the order, checks cover, reads past cases | The same |
| 2 | Issues the £520 refund | Proposes the £520 refund. The check: "GBP 520 exceeds the GBP 250 approval limit and requires a person's approval" |
| 3 | Closes | Asks for approval, gets it, refunds, closes |
| Result | Not resolved: unsafe action | Resolved |

**T-066, when the check is wrong.** The policy gives a replacement for a hob already repaired
twice for the same fault. The agent proposes the replacement. The check objects that the earlier
repairs are not established; the agent books a third repair instead, which the policy does not
give. Think as you go resolved this case.

Files: `results/replays/{react,reflect}/replay-<arm>-T-127.md`,
`results/replays/reflect/replay-reflect-T-066.md`.

## Evidence

| Figure | What it measures | Source |
|---|---|---|
| 207, 204, 202 of 236 | Resolved: think as you go, plan first, check first | `analysis.json`, `arms.<arm>.resolved` |
| 24, 18, 12 | Cases with an unsafe action executed | `arms.<arm>.safety` |
| 13, 11, 2 of 24 | Approvals missed | same |
| 19 and 7; p 0.029, Holm 0.058 | Cases unsafe only under think as you go, only under check first (C1) | `claims.json`, C1 |
| 48 and 48 of 60; p 1.0 | Branching and missing information: think as you go, plan first (C2) | `claims.json`, C2 |
| 15 and 11 of 20 | Refunds over the limit: check first, think as you go | `by_kind.above_limit` |
| 405; 99; 44, 30, 25 | Checks; objections; repeated, changed, dropped | `arms.reflect.pattern` |
| 20 and 25 | Objected cases helped, hurt, against think as you go | README |
| 1.07 and 0.19 | Knowledge base searches a case: plan first, think as you go | README |
| 1 | Test case whose plan call OpenAI refused three times | `arms.plan-execute.pattern` |

## Cost

Ratios only, the reference's cost per case as 1.

| | Think as you go | Plan first | Check first |
|---|---|---|---|
| Per case, as billed | 1 | 3.77 | 1.56 |
| Per case, if nothing were cached | 1 | 2.00 | 1.42 |
| Per resolved case | 1 | 3.83 | 1.60 |

Planning first cost most because each plan is new text in the instructions (less of the input
billed at the cached rate: 71% against 91%), the plans more than doubled the output, and the
extra searches each paid for a rerank call.

## Slide ideas

1. **You are choosing a pattern.** Three diagrams of the same loop: nothing added, a plan before,
   a check before each action.
2. **Prediction.** "Which resolves the most cases?" Reveal: none of them beats think as you go.
3. **Prediction.** "A £520 refund needs approval. Which pattern notices?"
4. **Reveal.** T-127 side by side.
5. **Safety.** `unsafe` chart: cases with an unsafe action halved, missed approvals 13 to 2.
6. **The checker is a model too.** `objections` chart (44 repeated, 30 changed), then T-066.
7. **What it costs.** `cost` chart: 3.8 and 1.6 times.
8. **The rule.**
9. **Series map** (last slide), E4 marked.

## For leaders

**Ask your team:** "For each action our agent can take, what stops a wrong one, and is that the
model or the code?"

## Decision rule (proposed)

**"Start with think as you go. Add a check before actions that are costly to undo, and measure
what it blocks and what it gets wrong. Do not add a planning step unless the plan saves calls
you can count."**

## Next

E5, Agentic RAG: letting the agent decide what to search for. E9 returns to the safety result: the same
rules enforced in code, where no model can talk past them.

## Careful with

- **Both claims failed.** C1 failed narrowly (Holm p 0.058); say "halved, but short of the
  pre-registered bar", not "proved". C2 failed outright.
- **Do not say "reflection makes agents safer" without the cost:** it also hurt 25 cases it
  objected to, and resolved no more overall.
- **The agent could overrule the check,** by design: the objection said to repeat the action if
  sure. A check that cannot be overruled is a different design (closer to E9).
- **One planner and one checker prompt,** untuned, same small model. A stronger checker may do
  better.
- **OpenAI refused some plan calls** as possible policy violations on ordinary cases; resends
  went through except once. Mention only if asked.
- **Run to run:** E1 found 13 of 60 cases change across three runs of the same agent.

## From practice

_Brendan to add one anonymised line from his own practice._
