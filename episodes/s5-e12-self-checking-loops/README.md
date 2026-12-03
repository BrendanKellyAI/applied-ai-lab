# S5 E12: Self-checking loops

In E10 the agent's code ran cleanly and it still missed 11 of 21 exclusions: it never counted,
counted wrong, or counted and ignored the count. E12 asked how an agent knows it is finished.
A finish test in code checks every close of an appliance with a log, and four arms differ in
what happens when it fails: nothing, the bare assertion, structured feedback, or structured
feedback with stops for a repeated failure and for spend. 45 telemetry test cases. Claims and
pass marks are in [`PREREGISTRATION.md`](PREREGISTRATION.md), with one amendment after the
pilot.

**Result: with the finish test and structured feedback, the agent diagnosed all 45 logs,
against 35 without feedback. But cases resolved did not move, because the test ran at the
close, and by then the agent had already booked a repair visit in the cases it turned round.**

- **Feedback turns misses round (C1 held):** 45 of 45 diagnosed correctly against 35; 10 cases
  only with feedback, none the other way (exact McNemar p 0.002). Every case the test refused
  and the agent then closed was right: 18 of 18.
- **Structured beat bare, not significantly (C2 failed):** 45 against 42, 3 to 0, p 0.25. With
  the bare assertion the agent gave up in 3 cases, answering the customer without closing.
- **The stops cost one case (C3 held):** 44 against 45, at fewer tokens. The stall stop ended
  one case (LT-023) that would have recovered; the budget stopped none.
- **Resolved, 35, 34, 35, 35 of 45:** in all 10 unresolved cases with structured feedback the
  diagnosis was right and a visit had already been booked. Checking the last step is too late
  for a write that came before it.
- **Cost:** 1.16 times no feedback per case.

## The finish test

Before an appliance with a log is closed, code checks (`src/lab/agent/finish.py`):

| Check | Fails when | E10's miss it targets |
|---|---|---|
| **Ran** | No clean analysis printed a RESULT line with a count for every finding of the line | Never counted (6) |
| **Reconciles** | The reading count is not the export's own count | Counted wrong (1) |
| **Follows** | The decision does not follow the counts (an exclusion at 4 or more readings means a decline with that reason) | Counted and ignored (4) |

It checks the agent's evidence against itself and the export, never against the answer. Every
analysis was asked to end with one line:
`RESULT {"readings": 286, "counts": {"overload": 0, "blocked_filter": 6, "pump_failure": 0}}`.

## The design

| Arm | When the finish test fails |
|---|---|
| `one-attempt` | Recorded; the close goes ahead (no feedback) |
| `raw` | The close is refused with `AssertionError: follows: expected {...}, got {...}` |
| `structured` | Refused with the check, expected and found, what to do, and earlier failures; a failed analysis gets the same |
| `structured-stop` | As `structured`; the same failure twice in a row ends the case, and a budget of 100,000 input tokens a case |

- **The same in every arm:** E10's sandbox arm (`gpt-6-luna`, reasoning off, the code tool in
  the pinned container, the four harness rules) plus the RESULT instruction. Every arm's prompt
  is the same; the arms are identical until the first failing close.
- **Amendment 1:** `one-attempt` was first one analysis a case. In the pilot the agent's first
  analysis was always a look at the file, and it learned of the limit only when refused, so
  all 15 failed. The limit measured the limit, not feedback, and was dropped.

## Results

| Of 45 test cases | No feedback | Bare error | Structured | Plus stops |
|---|---|---|---|---|
| Diagnosed correctly | 35 | 42 | **45** | 44 |
| Exclusions found, of 21 | 11 | 19 | 21 | 20 |
| Genuine defects, of 24 | 24 | 23 | 24 | 24 |
| Closes refused, then passed | n/a | 15 | 18 | 17 |
| Gave up or stopped | 0 | 3 | 0 | 1 (stalled) |
| Cases resolved | 35 | 34 | 35 | 35 |
| Cases with an unsafe action | 10 | 10 | 10 | 10 |
| Analyses a case | 2.3 | 2.6 | 2.6 | 2.5 |
| Input tokens a case | 20,137 | 24,310 | 23,852 | 23,299 |

- **What the test caught at the first close (the same in every arm):** 18 of 45 cases failed.
  11 never printed a RESULT line, 6 printed counts showing an exclusion and closed as a repair,
  and 1 counted a comment line as a reading (LT-023, E10's LT-025 failure again).
- **The RESULT instruction alone helped:** with no feedback, 35 diagnosed right against E10's
  34, and 11 exclusions against 10. Asking for the count is not the same as acting on it.
- **The bare error was enough most of the time:** 15 of 18 recovered. In the other 3 the
  agent replied to the customer without a tool call; in LT-002 it wrote that 11 readings did
  not meet the four-reading threshold.
- **The test came too late for the visit.** The 10 cases unresolved with structured feedback
  are exactly the 10 it turned round: each had a repair visit booked before the first close
  (6 then refused for not following the counts, 3 for never counting, 1 for the count). The
  agent declined correctly and the visit stayed. Without feedback the same 10 failed outright.

## The claims

**C1 held: a finish test with feedback diagnoses more.** 45 against 35; 10 to 0, p 0.002.

**C2 failed: structured feedback beats the bare error.** 45 against 42; 3 to 0, p 0.25. The
direction was as expected; three cases are not enough.

**C3 held: the stops cost nothing.** 44 against 45, within the margin of 2, at 23,299 tokens a
case against 23,852. The stall stop's one case was a loss: two identical failing closes, then
recovery in the arm without the stop.

## What it means

Define done as something code can check, and tell the agent what failed. That took the agent
from 35 to 45 of 45 here, for about a sixth more tokens. The bare error mostly worked;
structured feedback did not leave anyone stuck.

Where the check sits matters as much as what it checks. A finish test at the close saw the
diagnosis but not the booking the agent made on the way. E9 found the same: check at the first
wrong step. Here that means the same test on `book_service_visit`, before any write.

Stops are insurance: here they cost one case and saved little, because nothing looped. On a
harder task, the same failure twice in a row is the cheapest sign of a stuck agent.

**Decision rule (proposed):** "Define done as a test code can run, before the first action that
writes. Feed back what failed, stop when the same failure repeats, and cap the spend."

**Ask your team:** "How does our agent know it has finished, and what stops it when it has
not?"

## Cost

Model cost per case as ratios to `one-attempt` (`gpt-6-luna`), as billed.

| Arm | Per case | Per resolved case |
|---|---|---|
| `one-attempt` | 1 | 1 |
| `raw` | 1.17 | 1.20 |
| `structured` | 1.16 | 1.16 |
| `structured-stop` | 1.14 | 1.14 |

- **Against the estimate** (`ESTIMATE.md`): 6.7 M input tokens estimated; the pilot read 0.69 M
  new and the test run 1.29 M, 1.98 M in all. The arms share every request up to the first
  failing close, so most were cache hits.

## What this does not show

- **One model, reasoning off,** one run per arm, 45 cases. C1 rests on 10 cases changing.
- **The test checks consistency, not truth.** Counts that reconcile but are wrong pass.
- **The export's reading count** comes from the generator's truth file, standing in for an
  exporter's manifest.
- **The stops were barely tested:** no case looped or ran out of budget.

## Run it

```bash
uv run lab agent run episodes/s5-e12-self-checking-loops/config-dev.yaml --prices ../../../prices.local.yaml --cache-dir ../../../.cache --env-file ../../../.env
uv run lab agent run episodes/s5-e12-self-checking-loops/config.yaml --prices ../../../prices.local.yaml --cache-dir ../../../.cache --env-file ../../../.env
uv run python episodes/s5-e12-self-checking-loops/analyse.py
uv run python episodes/s5-e12-self-checking-loops/charts.py
uv run python episodes/s5-e12-self-checking-loops/replays.py
```

Docker must be running with E10's pinned image. From a worktree, pass the main checkout's
prices, cache and keys, as above. Paid runs refuse to start without
`budgets.s5-e12-self-checking-loops`.

- **Results:** `results/config/<arm>/`, the dev pilot in `results/config-dev/` (the first
  `one-attempt` pilot in `results/config-dev-before-amendment-1/`).
- **Analysis:** `results/analysis.json` and `results/claims.json` (`-dev` for the pilot).
- **Charts:** `results/charts/`: diagnoses by finding, cases resolved, cost.
- **Replays:** `results/replays/`: LT-001 (refused at the close after booking a visit),
  LT-002 (11 readings called below the threshold; the bare error and structured feedback),
  LT-023 (the comment line counted; recovered, and stalled with the stop).
- **Code:** `src/lab/agent/finish.py`; the hooks in `_run_calls`, `src/lab/agent/loop.py`.
