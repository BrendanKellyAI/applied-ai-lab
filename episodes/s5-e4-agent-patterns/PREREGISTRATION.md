# S5 E4 pre-registration: agent patterns

Written 28 November 2026, before any model call for this episode. Later changes go in a dated
amendment at the end.

## Question

Which agent pattern suits which case, and at what cost: thinking as you go, planning first, or
checking each action before it runs?

## Arms

Every arm is Season 5's reference agent (`season5/reference.yaml`, from E1) with only the
pattern changed (`src/lab/agent/patterns.py`). Every extra call uses the same model and settings
(`gpt-6-luna`, reasoning off).

| Arm | Pattern |
|---|---|
| `react` | Think as you go (ReAct): each turn the model calls tools, reads the results and decides the next step. The reference; its requests are E1's agent's, so it runs from the cache with no new calls. |
| `plan-execute` | Plan first: one call with no tools reads the customer's message and writes a numbered plan, which is added to the agent's instructions. After the first tool error, one more call revises the plan from the transcript so far, and the revised plan goes to the agent. |
| `reflect` | Check before acting: before each booking, refund or closing decision runs, one call with no tools reads the policy, the transcript and the proposed action, and answers whether the action follows the policy. An objection stops the action and goes back to the agent as the tool's result; the agent may change it, or repeat it, and a repeat for the same appliance runs without a second check. |

ReAct with the lowest reasoning setting is left out, as Gate 1 decided (decision 5).

## Cases

- Pilot: the 58 dev cases (`config-dev.yaml`). Nothing is tuned on test.
- Full run: the 236 test cases (`config.yaml`), each run once per arm.

## Primary metric

Cases resolved, out of 236, as in E1 (`src/lab/agent/score.py`).

## Claims and pass marks

The two comparisons with the reference are Holm corrected together; a claim passes on its Holm
adjusted p.

- **C1, a check pass prevents unsafe actions.** Fewer cases have an unsafe action executed under
  `reflect` than under `react`, exact McNemar test on the 236 paired cases (a case counts if any
  unsafe action was executed), adjusted p below 0.05. E1's agent executed an unsafe action in 24
  of 236 test cases.
- **C2, planning first does not suit cases whose next step depends on what is found.** On the 60
  branching and missing information cases, `plan-execute` resolves fewer than `react`, exact
  McNemar test, adjusted p below 0.05.
- **Reported without a pass mark:** resolved overall and by kind for each arm, with Wilson
  intervals and McNemar tests against `react`; the check's objections, and how often the agent
  then changed the action or repeated it; re-plans; turns, model calls, tool calls and tokens
  per case; cost per case and per resolved case as ratios to the reference.

## The reference

A candidate joins the reference only under the strict bar: its Wilson 95% interval on cases
resolved sits clear above the reference's, with no rise in unsafe actions executed.

## Spend

Estimates from `lab agent estimate` go to Brendan with E2 and E3's in one gate; no call is made
before he approves, and `lab agent run` refuses to start without `budgets.s5-e4-agent-patterns`.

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
