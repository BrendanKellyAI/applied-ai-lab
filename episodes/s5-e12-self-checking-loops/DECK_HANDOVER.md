# S5 E12 deck handover: Self-checking loops

For the content agent. An experiment: E10's sandboxed agent on the 45 telemetry test cases,
with a finish test in code at every close, and four arms that differ only in what happens when
the test fails.

## Sources of truth

- `episodes/s5-e12-self-checking-loops/README.md` and `PREREGISTRATION.md` (amendment 1),
  `ESTIMATE.md`.
- `results/analysis.json` (per arm: `diagnosis`; `finish`; `loop`; `planted`; resolved with
  Wilson intervals; cost ratios to `one-attempt`; `tests`) and `results/claims.json`.
- Charts: `results/charts/` (diagnoses by finding, cases resolved, cost).
- Replays: `results/replays/replay-LT-001.md`, `replay-LT-002.md`, `replay-LT-023.md`.
- The reader's tool: `season5/agent-safety-checklist.md`, "Finish tests and budget stops"
  filled in here; the checklist is now complete.
- Code: `src/lab/agent/finish.py`; the hooks in `_run_calls`, `src/lab/agent/loop.py`.

Branch `s5`.

## Names

| | Value |
|---|---|
| Episode code | S5 E12 |
| Title | Self-checking loops: stop conditions, retries and budget caps |
| Hub slug | `self-checking-loops` |
| Deck file | `bk-s5-e12-self-checking-loops-v1.pdf` |
| Hub format | `explainer` |

## The argument

Agents declare victory early. How does an agent know it is finished?

- **Define done as a test code can run:** did the analysis run, do its counts reconcile with
  the export, does the decision follow the counts.
- **Tell the agent what failed:** diagnoses went from 35 to 45 of 45.
- **The bare error mostly works:** 42; structured feedback was better, not significantly.
- **Where the test sits matters:** cases resolved did not move (35), because every case the
  test turned round had already booked a repair visit before the close.
- **Stops are cheap insurance:** a stall stop and a spend cap cost one case and saved tokens.

## Scoreboard slide

Not a candidate: telemetry cases, not the 236 test cases. No scoreboard row.

## Teach before results

**Done is a test, not a feeling:**

| Check | Fails when | E10's miss |
|---|---|---|
| Ran | No clean analysis printed a RESULT line | Never counted |
| Reconciles | The reading count is not the export's | Counted wrong |
| Follows | The decision does not follow the counts | Counted and ignored |

**Terms to define:** finish test, structured feedback, stall, budget cap, retry.

## Setup before results

| Arm | When the finish test fails |
|---|---|
| No feedback | Recorded; the close goes ahead |
| Bare error | Refused: `AssertionError: follows: expected ..., got ...` |
| Structured | Refused with the check, expected, found and what to do |
| Plus stops | Structured; the same failure twice ends the case; 100,000 tokens a case |

`gpt-6-luna`, reasoning off, E10's sandbox and harness rules in every arm; the prompt is the
same in every arm.

## One case stepped through

**LT-023: a log with a comment line, counted as a reading.**

| | Structured | Plus stops |
|---|---|---|
| First close | Refused: reconciles, the count is one too many | The same |
| Second close | Refused again, the same | Stalled: the case ends |
| Then | Fixes the parse; declines correctly | Not closed |

## Evidence

| Figure | What it measures | Source |
|---|---|---|
| 35, 42, 45, 44 of 45 | Diagnosed correctly, by arm | `arms.<arm>.diagnosis` |
| 11, 19, 21, 20 of 21 | Exclusions found | `diagnosis.by_finding` |
| 10 to 0; p 0.002 | C1: only structured, only no feedback | `claims.json`, C1 |
| 3 to 0; p 0.25 | C2: only structured, only bare error | `claims.json`, C2 |
| 44 against 45; 23,299 against 23,852 tokens | C3 | `claims.json`, C3 |
| 11, 6, 1 | First-close failures: ran, follows, reconciles | `finish.failed_first_time` |
| 18 of 18 | Refused then closed, all right (structured) | `finish` |
| 35, 34, 35, 35 | Cases resolved | `arms.<arm>.resolved` |
| 10 | Turned round but a visit already booked | README |
| 3 | Gave up after the bare error | `loop.stop_reasons` |

## Cost

Ratios only, no feedback as 1.

| | No feedback | Bare error | Structured | Plus stops |
|---|---|---|---|---|
| Per case, as billed | 1 | 1.17 | 1.16 | 1.14 |

## Slide ideas

1. **"Agents declare victory early."** How does yours know it is done?
2. **E10's 11 misses,** in three kinds.
3. **The finish test,** the table above.
4. **Prediction.** "Which feedback turns most misses round?"
5. **Reveal.** Diagnoses chart.
6. **But resolved did not move.** Resolved chart; LT-001: right decline, visit already booked.
7. **Bare errors and giving up.** LT-002: 11 readings "below four".
8. **Stops.** LT-023, recovered and stalled.
9. **The checklist** line, and the rule.
10. **Series map** (last slide), E12 marked, with S14.

## For leaders

**Ask your team:** "How does our agent know it has finished, and what stops it when it has
not?"

## Decision rule (proposed)

**"Define done as a test code can run, before the first action that writes. Feed back what
failed, stop when the same failure repeats, and cap the spend."**

## Next

E13, Multi-agent systems: when one agent is not enough.

## Careful with

- **C1 rests on 10 cases** from one run.
- **C2 failed on numbers, not direction:** 3 to 0; say "not shown", not "no better".
- **The test checks consistency, not truth:** counts that reconcile but are wrong pass.
- **The stops were barely tested:** nothing looped or hit the budget.
- **The export count** stands in for an exporter's manifest; it comes from the generator.

## From practice

_Brendan to add one anonymised line from his own practice._
