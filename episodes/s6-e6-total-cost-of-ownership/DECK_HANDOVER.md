# S6 E6 deck handover: Total cost of ownership

For the content agent. A teaching deck with a worked three-year sheet. Model calls are measured; every other line is an invented input.

## Sources of truth

- `episodes/s6-e6-total-cost-of-ownership/README.md` (result, tables, limits) and `episodes/s6-e6-total-cost-of-ownership/results/results.json`.
- Chart: `episodes/s6-e6-total-cost-of-ownership/results/charts/s6-e6-total-cost-of-ownership-slide.svg`.
- `season6/rates.yaml` (dated list prices, with sources) and `season6/case/assumptions.yaml` (every invented input, with a low and a high).

Branch `s6`.

## Names

| | Value |
|---|---|
| Episode code | S6 E6 |
| Title | Total cost of ownership: build, run and maintain |
| Hub slug | `total-cost-of-ownership` |
| Deck file | `bk-s6-e6-total-cost-of-ownership-v1.pdf` |
| Hub format | `explainer` |

## The argument

A business case that shows only the API bill leaves out almost everything.

- **Building is a one-off. Upkeep is not.** For all three systems, three years of upkeep cost more
  than the build.
- **Models change under you.** Each change means testing again; S3 E9 showed why.
- **Model calls were the smallest line:** under 0.3% of the total for each system.

## Teach before results

**Terms to define:** total cost of ownership, upkeep, platform.

**One line stepped through:** the warranty agent's upkeep.

4 days a month, at GBP 600 a day, for 36 months: **GBP 86,400.** The build was 90 days, GBP 54,000.

## The worked sheet

GBP over three years, undiscounted.

| | Triage | Reply drafts | Warranty agent |
|---|---|---|---|
| Build | 9,000 | 24,000 | 54,000 |
| Upkeep | 21,600 | 43,200 | 86,400 |
| Model changes | 7,200 | 14,400 | 21,600 |
| Platform | 1,800 | 5,400 | 10,800 |
| Model calls | 53 | 225 | 35 |
| Total | 39,653 | 87,225 | 172,835 |

## Evidence

| Figure | What it measures | Source, in `results.json` |
|---|---|---|
| 0.13%, 0.26%, 0.02% | Model calls, share of the three-year cost: triage, drafts, warranty agent | `systems.triage.model_calls_share`; `systems.drafts.model_calls_share`; `systems.warranty.model_calls_share` |
| GBP 86,400; GBP 54,000 | Warranty agent: upkeep; build | `systems.warranty.lines` |

## Slide ideas

1. **The business case with one line in it:** the API bill.
2. **What is missing?** Reader names the lines before the next slide.
3. **The five lines,** as an iceberg-free stack: build, upkeep, model changes, platform, model calls.
4. **Prediction:** "Which line is the largest after three years?"
5. **Reveal:** the chart. Upkeep.
6. **The bar you cannot see:** GBP 35 of model calls.
7. **Who does the upkeep?** Checking quality, fixing prompts, updating the library, answering users.
8. **When this changes:** very high volume, long documents, dearer models.
9. **The rule.**
10. **Series map** (last slide), E6 marked.

## For leaders

**Ask your team:** "Who looks after this in year two?"

## Decision rule (proposed)

**"Before approving a build, ask who will look after it and for how many days a month. That line usually outgrows the build."**

## Next

E7, Model routing: sending simple requests to a cheaper model.

## Careful with

- **The sizes are inputs, not findings.** The finding is how little the model calls are. Label the rest "invented".
- **"Usually" in the rule is judgement,** from the invented sheet. Do not present it as measured.
- **The models are the cheapest available.** A dearer one changes the picture; say so.
- **People's review time is not here;** it is in E3 and E11.
- **Halvard and its business inputs are invented:** staff cost, minutes, volumes, build and upkeep days, the cost of a mistake. Token use and quality are measured. Label each.
- **Show ratios and break-even points first.** Provider prices date quickly; when one is shown, add "list price, 29 December 2026".

## From practice

_Brendan to add one anonymised line from his own practice._
