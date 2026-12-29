# S6 E5 deck handover: AI cost forecasting

For the content agent. A calculation over usage this course already recorded, with no new model calls. There is no pre-registered claim, because the results it draws on were known first: do not write "claim held".

## Sources of truth

- `episodes/s6-e5-cost-forecasting/README.md` (result, tables, limits) and `episodes/s6-e5-cost-forecasting/results/results.json`.
- Chart: `episodes/s6-e5-cost-forecasting/results/charts/s6-e5-cost-forecasting-slide.svg`.
- `season6/rates.yaml` (dated list prices, with sources) and `season6/case/assumptions.yaml` (every invented input, with a low and a high).
- `season6/forecasts.yaml` (all 21 estimates and what was then used).

Branch `s6`.

## Names

| | Value |
|---|---|
| Episode code | S6 E5 |
| Title | AI cost forecasting: from a pilot to a monthly budget |
| Hub slug | `cost-forecasting` |
| Deck file | `bk-s6-e5-cost-forecasting-v1.pdf` |
| Hub format | `explainer` |

## The argument

Finance wants next year's number. How wrong will it be? Season 5 wrote an estimate before every run
and counted the tokens after it, 21 times.

- **A rehearsal without the model was unreliable:** 0.42 to 1.74 times the estimate.
- **So was borrowing from another experiment:** 0.40 to 1.43 times.
- **A small pilot of the real thing was close:** 0.95 to 1.13 times.
- **Agents are the hard case,** because the number of steps is not known in advance, and each step
  resends the conversation.

## Teach before results

**Terms to define:** pilot, estimate, range, spending cap.

**One miss stepped through:** Season 5's first agent run.

| | Input tokens |
|---|---|
| Estimated, with a stand-in that uses one tool a step | 6.49 million |
| Used by the real model, which used several tools a step | 2.75 million |
| Actual against estimate | 0.42 times |

It came in cheap. The next episode's rehearsal missed the other way, at 1.74 times.

## Evidence

| Figure | What it measures | Source, in `results.json` |
|---|---|---|
| 6 runs, 0.42 to 1.74, median 1.16 | Actual against estimate, from a rehearsal with no model calls | `actual_over_estimate.dry_run` |
| 10 runs, 0.4 to 1.43, median 0.95 | From an earlier, different experiment | `actual_over_estimate.earlier_run` |
| 5 runs, 0.95 to 1.13, median 1.02 | From the experiment's own pilot | `actual_over_estimate.own_pilot` |
| 0.97; 0.92 to 1.09; 0.41 to 1.68 | Warranty agent, GBP of model calls a month: expected; range from an own pilot; range from a rehearsal | `model_bill_a_month.warranty.expected`; `model_bill_a_month.warranty.own_pilot.0`; `model_bill_a_month.warranty.own_pilot.1`; `model_bill_a_month.warranty.dry_run.0`; `model_bill_a_month.warranty.dry_run.1` |

## Slide ideas

1. **"What will it cost next year?"**
2. **Three ways to estimate:** rehearse without the model, borrow from another project, run a small pilot.
3. **Prediction:** "Which was closest, and how far out were the others?"
4. **Reveal:** the chart.
5. **Why agents are hard:** each step resends the conversation; draw it.
6. **One miss, stepped through.**
7. **Give a range, not a number,** and say what it came from.
8. **The seat belt:** a spending cap at the provider.
9. **The rule.**
10. **Series map** (last slide), E5 marked.

## For leaders

**Ask your team:** "Was this budget built from a pilot, or from a guess?"

## Decision rule (proposed)

**"Budget from a pilot on your own work, give a range, and set a spending cap at the provider. Without a pilot, plan for up to twice the estimate."**

## Next

E6, Total cost of ownership: build, run and maintain.

## Careful with

- **Only 5 runs came from an own pilot,** from two experiments. Say "close in all five", not "always accurate".
- **"Up to twice" is a rounded-up margin** over the worst miss (1.74), not a measurement.
- **It covers tokens for each run,** not growth in use, which often moves a bill more.
- **Halvard and its business inputs are invented:** staff cost, minutes, volumes, build and upkeep days, the cost of a mistake. Token use and quality are measured. Label each.
- **Show ratios and break-even points first.** Provider prices date quickly; when one is shown, add "list price, 29 December 2026".

## From practice

_Brendan to add one anonymised line from his own practice._
