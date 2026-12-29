# S6 E10 deck handover: AI vendor pricing

For the content agent. A teaching deck: three ways vendors charge for AI, who carries the risk in each, and Halvard's own cost as a yardstick. No experiment, and no vendor named.

## Sources of truth

- `episodes/s6-e10-vendor-pricing/README.md` (result, tables, limits) and `episodes/s6-e10-vendor-pricing/results/results.json`.
- Chart: `episodes/s6-e10-vendor-pricing/results/charts/s6-e10-vendor-pricing-slide.svg`.
- `season6/rates.yaml` (dated list prices, with sources) and `season6/case/assumptions.yaml` (every invented input, with a low and a high).
- `season3/deck-handovers/s3-e8-build-buy-or-managed.md` (who should own each layer).

Branch `s6`.

## Names

| | Value |
|---|---|
| Episode code | S6 E10 |
| Title | AI vendor pricing: per token, per seat or per outcome |
| Hub slug | `vendor-pricing` |
| Deck file | `bk-s6-e10-vendor-pricing-v1.pdf` |
| Hub format | `explainer` |

## The argument

How a vendor charges decides who pays when things go wrong.

- **Per token:** you pay for use, long cases and wrong answers.
- **Per seat:** a steady bill, whatever the use. You pay for seats nobody uses.
- **Per outcome:** you pay for results, if "result" is defined well.
- **Your yardstick is your own cost per finished task,** build and upkeep included. A price far
  above the token cost can still be fair, because most of the cost was never the tokens.

## Teach before results

**Terms to define:** per token, per seat, per outcome.

| You pay | More use than planned | Long or hard cases | Wrong answers |
|---|---|---|---|
| Per token | You | You | You |
| Per seat | The vendor, up to a fair use limit | The vendor | You |
| Per outcome | You, for work done | The vendor | The vendor, if "outcome" is defined well |

**One yardstick stepped through:** reply drafts. Three years of ownership is GBP 87,225, or GBP
2,423 a month. Divided by 6,300 drafts a month: GBP 0.39 each. Divided by the 89% that are right:
**GBP 0.43 a finished draft.**

## Evidence

| Figure | What it measures | Source, in `results.json` |
|---|---|---|
| GBP 0.06, 0.38500000100000004, 1.875000001 | Own cost per task: triage, drafts, warranty agent | `systems.triage.per_task`; `systems.drafts.per_task`; `systems.warranty.per_task` |
| GBP 0.062000001, 0.434000001, 2.03 | Own cost per finished task, same order | `systems.triage.per_finished_task`; `systems.drafts.per_finished_task`; `systems.warranty.per_finished_task` |
| GBP 0.00008, 0.00099, 0.00038 | Of which model calls, per task | `systems.triage.model_calls_per_task`; `systems.drafts.model_calls_per_task`; `systems.warranty.model_calls_per_task` |

## Slide ideas

1. **Three quotes for the same job:** per token, per seat, per outcome.
2. **Each one, in a line.**
3. **Who pays when ...** use doubles, a case runs long, the answer is wrong? The table, one row at a time.
4. **Prediction:** "The model costs a tenth of a penny a draft. What is a fair price for a finished one?"
5. **Reveal:** the chart; about 43 pence, to match building it.
6. **The sum,** stepped through.
7. **What is an outcome?** Four questions to ask: who decides it is resolved, does it count twice if it comes back, is a handover charged, what is the minimum spend?
8. **The rule.**
9. **Series map** (last slide), E10 marked.

## For leaders

**Ask your team:** "Under this contract, who pays when the answer is wrong?"

## Decision rule (proposed)

**"Choose the pricing that puts each risk on whoever can control it, and compare every quote with your own cost per finished task."**

## Next

E11, The AI business case: costs, payback and when to stop.

## Careful with

- **Name no vendor and rank none.**
- **The risk table is reasoning,** not a measurement. Real contracts mix the three.
- **The yardstick uses invented build and upkeep costs.** 43 pence is Halvard's figure, not a market price.
- **S3 E8 decided what to own;** this episode only covers how it is priced.
- **Halvard and its business inputs are invented:** staff cost, minutes, volumes, build and upkeep days, the cost of a mistake. Token use and quality are measured. Label each.
- **Show ratios and break-even points first.** Provider prices date quickly; when one is shown, add "list price, 29 December 2026".

## From practice

_Brendan to add one anonymised line from his own practice._
