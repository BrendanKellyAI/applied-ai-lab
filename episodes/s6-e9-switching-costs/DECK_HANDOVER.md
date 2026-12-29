# S6 E9 deck handover: Switching costs

For the content agent. A calculation over usage this course already recorded, with no new model calls. There is no pre-registered claim, because the results it draws on were known first: do not write "claim held".

## Sources of truth

- `episodes/s6-e9-switching-costs/README.md` (result, tables, limits) and `episodes/s6-e9-switching-costs/results/results.json`.
- Chart: `episodes/s6-e9-switching-costs/results/charts/s6-e9-switching-costs-slide.svg`.
- `season6/rates.yaml` (dated list prices, with sources) and `season6/case/assumptions.yaml` (every invented input, with a low and a high).
- `field-notes/s3-e9-model-change/` (the three switches) and `field-notes/s2-e12-embedding-swap/`.

Branch `s6`.

## Names

| | Value |
|---|---|
| Episode code | S6 E9 |
| Title | Switching costs: what it costs to change AI model or provider |
| Hub slug | `switching-costs` |
| Deck file | `bk-s6-e9-switching-costs-v1.pdf` |
| Hub format | `explainer` |

## The argument

Prices change and models retire. What does it cost to move, and what does it cost to stay?

- **The work costs more than the tokens.** One switch is about GBP 2,400 of testing and fixing. The
  whole model bill is GBP 6.25 a month.
- **None of the three alternatives was cheaper anyway:** 1.2 to 1.4 times today's bill.
- **Staying is not free either.** Google lists two models at double the price from 1 January 2027.
- **So be ready to move, and move for a reason other than price.**

## Teach before results

**Terms to define:** switching cost, model retirement, test set.

**The sum, stepped through:** a firm on gpt-5.6-luna, thinking of moving to today's model.

| Step | Figure |
|---|---|
| Saving a month, at Halvard's volume | GBP 1.71 |
| One switch | GBP 2,400 (4 days, invented) |
| Contacts a month needed to recover it in a year | about 740,000 |
| Halvard has | 6,300 |

## Evidence

| Figure | What it measures | Source, in `results.json` |
|---|---|---|
| GBP 6.25 | Today's model bill a month, answers and search | `today.bill_a_month` |
| 1.27x, 1.16x, 1.43x | Bill against today's: previous version, claude-haiku-5-5, gemini-3.5-flash-lite | `models.gpt-5.6-luna.bill_to_today`; `models.claude-haiku-5-5.bill_to_today`; `models.gemini-3.5-flash-lite.bill_to_today` |
| 461, 456, 436 of 520 | Handled right, same order (today's model: 461) | `models.gpt-5.6-luna.right`; `models.claude-haiku-5-5.right`; `models.gemini-3.5-flash-lite.right` |
| 737,707, 1,291,296, 465,408 | Contacts a month at which moving to today's model pays back in a year, same order | `models.gpt-5.6-luna.contacts_a_month_for_moving_back_to_pay_in_a_year`; `models.claude-haiku-5-5.contacts_a_month_for_moving_back_to_pay_in_a_year`; `models.gemini-3.5-flash-lite.contacts_a_month_for_moving_back_to_pay_in_a_year` |
| 2.0x from 2027-01-01 | Announced price change, gemini-3.6-flash and gemini-3.8-flash | `announced_changes.gemini-3.8-flash` |

## Slide ideas

1. **A provider changes its price.** Do you move?
2. **What moving involves:** rerun the tests, fix the prompts, check what changed.
3. **From S3 E9:** the totals barely moved, but 18 to 41 answers changed. That is why you test.
4. **Prediction:** "How many contacts a month before a cheaper model pays for the switch?"
5. **Reveal:** about 740,000. Halvard has 6,300.
6. **Were the others cheaper?** The chart: no.
7. **The price of staying:** a doubling, announced; retirement, certain.
8. **Be ready to move:** a test set, and one place in the code where the model is named.
9. **The rule.**
10. **Series map** (last slide), E9 marked.

## For leaders

**Ask your team:** "If our model were retired next month, how would we know the new one works?"

## Decision rule (proposed)

**"Keep a test set ready so a forced switch takes days. Move for quality, risk or retirement; for price, only when the yearly saving is larger than the work."**

## Next

E10, AI vendor pricing: per token, per seat or per outcome.

## Careful with

- **S3 E9 published 1.8 to 3.4 times;** these are 1.2 to 1.4 because they include the search step and use December's prices. Do not mix the two.
- **The Google arm had a different judge.** Do not rank it on quality.
- **Four days a switch is invented.**
- **The announced prices come from the provider's page, read 29 December 2026.** Check them again before publishing: the date will have passed.
- **Halvard and its business inputs are invented:** staff cost, minutes, volumes, build and upkeep days, the cost of a mistake. Token use and quality are measured. Label each.
- **Show ratios and break-even points first.** Provider prices date quickly; when one is shown, add "list price, 29 December 2026".

## From practice

_Brendan to add one anonymised line from his own practice._
