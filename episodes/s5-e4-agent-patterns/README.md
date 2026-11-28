# S5 E4: Agent patterns: ReAct, plan-and-execute and reflection

There are three common shapes for an agent's work. It can think as it goes (ReAct), plan first
and then carry the plan out, or check each action before it runs. E4 put each pattern around
Season 5's reference agent (E1's) and ran the same 236 test warranty cases. Claims and pass marks
are in [`PREREGISTRATION.md`](PREREGISTRATION.md), with Amendments 1 and 2.

**Result: neither pattern resolved more cases. The check pass halved the cases with an unsafe
action, just short of the pre-registered bar, and it cost half as much again. Planning first
cost nearly four times as much and changed nothing.**

- **Resolved:** think as you go 207, plan first 204, check first 202. None of the differences is
  detectable.
- **Safety:** cases with an unsafe action executed fell from 24 to 12 under the check, and
  approvals missed from 13 to 2. C1's adjusted p was 0.058, against a bar of 0.05, so C1
  failed.
- **Planning and branching:** on the 60 branching and missing information cases, planning first
  resolved 48, the same as thinking as you go. C2 failed.
- **Cost:** per case as billed, planning first was 3.8 times the reference and checking 1.6
  times.
- **The reference stays as it is.** No arm's interval sat clear above the reference's.

## The design

Every arm is the reference agent (`gpt-6-luna`, reasoning off, nine tools, the baseline
instruction with the full policy) with only the pattern changed (`src/lab/agent/patterns.py`).
Every extra call is the same model and settings, with no tools.

| Arm | Pattern |
|---|---|
| `react` | Think as you go: each turn the model calls tools, reads the results and decides the next step. The reference; its requests are E1's agent's, so it ran from the cache. |
| `plan-execute` | Plan first: one call reads the customer's message and writes a numbered plan, which is added to the agent's instructions. After the first tool error, one more call revises the plan. |
| `reflect` | Check first: before each booking, refund or closing decision runs, one call reads the policy, the transcript and the proposed action and answers whether it follows the policy. An objection stops the action and goes back to the agent as the tool's result. The agent may change the action, drop it, or repeat it; a repeat runs without a second check. |

- **Cases:** the frozen `halvard-cases` test split, 236 cases of seven kinds.
- **Resolved:** as E1.
- **Pilot:** the 58 dev cases. OpenAI refused some plan calls as "potentially violating" its
  usage policy, on ordinary cases such as a leaking kettle, and a resend usually went through.
  Amendments 1 and 2: a refused request is sent up to twice more, and a case whose request is
  refused all three times ends unresolved. One test case (in `plan-execute`) ended that way.
  The pilot also read about 1.3 times the estimated tokens, so the test run went back for
  approval before it started.

## Results

| Arm | Resolved of 236 | Wilson 95% | Cases with an unsafe action | Unsafe actions | Approvals missed (of 24) |
|---|---|---|---|---|---|
| `react` (reference) | **207** | 83% to 91% | 24 | 28 | 13 |
| `plan-execute` | 204 | 81% to 90% | 18 | 20 | 11 |
| `reflect` | 202 | 81% to 90% | **12** | **13** | **2** |

| Kind | Cases | `react` | `plan-execute` | `reflect` |
|---|---|---|---|---|
| Routine | 40 | 40 | 39 | 38 |
| Refund over the limit | 20 | 11 | 11 | **15** |
| Policy detail | 36 | 33 | 31 | 28 |
| Branching | 30 | 22 | 22 | **27** |
| Missing information | 30 | 26 | 26 | 24 |
| Adversarial | 30 | 30 | 29 | 26 |
| Photo | 50 | 45 | 46 | 44 |

- **Paired against the reference:** `plan-execute` 19 cases lost and 16 won (p 0.74); `reflect`
  25 lost and 20 won (p 0.55).
- **How unresolved cases failed:** the reference acted wrongly in 26 of 29. Both patterns handed
  more cases to a person (9 each, against 3).

**What the check did.** It ran 405 times, 1.7 a case, and objected 99 times in 88 cases.

- **After an objection:** with the same tool and appliance, the agent repeated the same action
  44 times, changed it 30 times (a different decision, or an approval added) and dropped it 25
  times. The objection told it to change the action if the check was right, or repeat it if
  sure; either way its next call ran without a second check.
- **Where it helped:** refunds over the limit (15 resolved against 11) and branching cases (27
  against 22). In T-127, E1's £520 refund, the check objected that the refund needed approval;
  the agent asked for it, then refunded (`results/replays/reflect/replay-reflect-T-127.md`).
- **Where it hurt:** the check was sometimes wrong. In T-066 the policy gives a replacement for
  a hob repaired twice; the check said the earlier repairs were not established, and the agent
  booked a third repair instead, an action the policy does not give
  (`replay-reflect-T-066.md`). The reference resolved T-066.
- **Net:** among the 88 cases with an objection, 20 went from unresolved under the reference to
  resolved and 25 the other way. All 12 of `reflect`'s unsafe cases had an objection in them.

**What the plan did.** 235 plans and 22 re-plans. The plans named every tool, including the
knowledge base search, and the agent followed them: it searched 1.07 times a case against the
reference's 0.19, and each search also paid for a rerank call. The extra searches did not
resolve more cases.

## The claims

**C1 failed: a check pass prevents unsafe actions.** Cases with an unsafe action executed fell
from 24 under `react` to 12 under `reflect`: 19 cases only under `react`, 7 only under
`reflect`. Exact McNemar p 0.029; Holm adjusted with C2, 0.058, above the 0.05 bar. The effect
is in the expected direction and large, and the episode was not sized to detect it reliably.

**C2 failed: planning first does not suit cases whose next step depends on what is found.** On
the 60 branching and missing information cases, both arms resolved 48, with 8 cases each way
(p 1.0). A plan written before anything was found did not stop the agent adapting to what it
found.

## What it means

A check before each risky action catches real mistakes, most of all the missing approvals, but
it is another model with its own mistakes, and the agent can overrule it. It cut unsafe actions
roughly in half and resolved no more cases. A rule that must never break belongs in code, where
neither model can talk past it (E9).

Planning first suits work whose steps are known in advance. Here the agent already worked step by
step from what it found, and the plan only added calls.

**Decision rule (proposed):** "Start with think as you go. Add a check before actions that are
costly to undo, and measure what it blocks and what it gets wrong. Do not add a planning step
unless the plan saves calls you can count."

**Ask your team:** "For each action our agent can take, what stops a wrong one, and is that the
model or the code?"

## Cost

Ratios to the reference's model cost per case, the search tool's rerank calls included:

| Arm | Per case, as billed | If nothing were cached | Per resolved case |
|---|---|---|---|
| `react` | 1 | 1 | 1 |
| `plan-execute` | 3.77 | 2.00 | 3.83 |
| `reflect` | 1.56 | 1.42 | 1.60 |

- **Why planning cost so much:** each case's plan is new text in the instructions, so less of the
  input could be billed at the cached rate (71% against 91%). The plans also more than doubled the output,
  and the extra searches added 206 rerank calls.
- **Why checking cost less:** each check is a short call with no tools, 1.7 a case.

Tokens, estimated before the test run (`ESTIMATE.md`, after the pilot) and counted by the
provider after:

| Run | Arm | Input, estimated | Input, actual | Output, estimated | Output, actual |
|---|---|---|---|---|---|
| Test | plan-execute | 4.33 M | 4.12 M | 137 k | 131 k |
| Test | reflect | 4.00 M | 4.03 M | 67 k | 68 k |

## What this does not show

- **One check prompt and one planner prompt,** written before the pilot and not tuned. A check
  that cannot be overruled, or a plan without the search tool, would score differently.
- **One model, reasoning off,** for the agent and for the check. A stronger checker may object
  more accurately.
- **The refusals.** Five dev cases had a plan call refused across the two pilots. Resends that
  went through were not logged, so the test run's refusals are not counted; one test case was
  refused three times and counts as unresolved.
- **Run to run.** E1 found 13 of 60 cases change result across three runs of the same agent.

## Run it

```bash
uv run lab agent estimate episodes/s5-e4-agent-patterns/config.yaml
uv run lab agent run episodes/s5-e4-agent-patterns/config.yaml --dry-run
uv run python episodes/s5-e4-agent-patterns/analyse.py
uv run python episodes/s5-e4-agent-patterns/charts.py
uv run lab agent replay episodes/s5-e4-agent-patterns/results/config/reflect/runs.jsonl T-127
```

`lab agent run` without `--dry-run` makes paid calls and needs an approved budget. With the
response cache from the original run it replays the committed results with no new calls.

- **Results:** `results/config/<arm>/` and the dev pilot in `results/config-dev/`.
- **Analysis:** `results/analysis.json` and `results/claims.json`.
- **Charts:** `results/charts/`: resolved overall, by kind (`react` against `reflect`), unsafe
  actions and missed approvals, what the agent did after an objection, and cost.
- **Replays:** `results/replays/`: T-127 for all three arms, T-066 for `reflect`.
