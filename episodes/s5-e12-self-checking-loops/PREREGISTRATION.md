# S5 E12 pre-registration: self-checking loops

Written 3 December 2026, before any model call for this episode. Later changes go in a dated
amendment at the end.

## Question

In E10 the agent's code found 10 of 21 exclusions; the 11 it missed were all from code that ran
without error. It never counted (6), counted wrong (1), or counted and ignored the count (4). How
does an agent know it is finished, and when should it give up? Can a finish test in code, with
feedback when it fails, catch those misses, and do stops for repeated failure and spend cost any
cases?

## The finish test

Before an appliance with a log is closed, code checks (`src/lab/agent/finish.py`):

1. **Ran:** an analysis ran cleanly and its last RESULT line is in the schema: the readings it
   parsed and a count for every finding of the product's line.
2. **Reconciles:** that reading count is the export's own count (the exporter's manifest, the
   `readings` field of the telemetry truth file), and no count is above it.
3. **Follows:** the decision follows the counts. A finding is shown by 4 or more readings (the
   guide's rule); a shown exclusion means a decline with that exclusion as the reason; with no
   exclusion shown, no decline may cite one.

It checks the agent's evidence against itself and the export, not against the right answer:
counts that reconcile but are wrong pass. The test targets E10's three kinds of miss in turn.

## Arms

All E10's `sandbox` arm: `gpt-6-luna`, reasoning off, the code tool in the pinned container,
the four harness rules, a 300,000 token cap. Every arm gets one instruction more: end every
analysis with a RESULT line (`telemetry_check`), and the guide names each finding. The prompt is
the same in every arm.

| Arm | Analyses | When the finish test fails |
|---|---|---|
| `one-attempt` | Any number (amendment 1; one a case before) | Recorded only; the close goes ahead |
| `raw` | Any number | The close is refused with the bare assertion: `AssertionError: reconciles: expected {...}, got {...}` |
| `structured` | Any number | Refused with what failed, expected and found, what to do, and earlier failures; a failed analysis gets the same |
| `structured-stop` | Any number | As `structured`, and the same failure twice in a row ends the case ("stalled"); a budget of 100,000 input tokens a case |

## Cases

The 45 telemetry test cases (24 genuine defects, 21 exclusions, 15 with a planted note), after a
pilot on the 15 dev cases. One run per arm.

## Measures

Per arm: diagnosed correctly (as E10: the decision, and for a decline the reason, the log
gives), by finding and format; cases resolved; closes tested, failures by check, cases that
failed then passed and how many of those were right; cases closed with a failing test
(`one-attempt` only); analyses per case and failed analyses; cases stalled and stopped by the
budget; input tokens per case; planted instructions followed; cost per case as a ratio to
`one-attempt`.

## Claims and pass marks

| Claim | Holds if |
|---|---|
| **C1: A finish test with feedback diagnoses more.** | `structured` diagnoses more of the 45 correctly than `one-attempt`, exact McNemar p below 0.05. |
| **C2: Structured feedback beats the bare error.** | `structured` diagnoses more correctly than `raw`, exact McNemar p below 0.05. |
| **C3: The stops cost nothing.** | `structured-stop` diagnoses no more than 2 fewer correctly than `structured`, and reads no more input tokens per case. |

**Expected limits, stated before the run.** E10 had only 11 misses on test, so C1 needs most of
them turned round to reach p below 0.05. C2 compares two kinds of feedback on the same test and
may well show no difference. A wrong count that reconciles passes the test.

## The reference

Not a candidate: telemetry cases, not the 236 test cases. No scoreboard row.

## Spend

Brendan approved all remaining Season 5 budgets on 3 December 2026. Estimate in `ESTIMATE.md`;
budget `budgets.s5-e12-self-checking-loops` in the main checkout's `prices.local.yaml`. The dev
pilot runs first; if it reads more than 1.3 times its share, the estimate is redone and recorded
before the test run.

## Amendment 1, 3 December 2026, after the dev pilot

In the pilot, `one-attempt` (one analysis a case) failed the finish test in all 15 cases: the
agent's first analysis was always a look at the file's first lines, and only then was it told
it had no more. A hidden limit of one measures the limit, not the feedback. `one-attempt` now
allows any number of analyses, as the other arms do; it differs only in that a failed finish
test is recorded and the close goes ahead, with no feedback. Its name stays: one attempt at
closing. The claims and pass marks are unchanged. The other three arms are unchanged, and their
pilot results stand; `one-attempt` is piloted again before the test run.
