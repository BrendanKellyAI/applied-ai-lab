# S6 E8 deck handover: Self-hosting an open model

For the content agent. A calculation over usage this course already recorded, with no new model calls. There is no pre-registered claim, because the results it draws on were known first: do not write "claim held".

## Sources of truth

- `episodes/s6-e8-self-hosting/README.md` (result, tables, limits) and `episodes/s6-e8-self-hosting/results/results.json`.
- Chart: `episodes/s6-e8-self-hosting/results/charts/s6-e8-self-hosting-slide.svg`.
- `season6/rates.yaml` (dated list prices, with sources) and `season6/case/assumptions.yaml` (every invented input, with a low and a high).
- `episodes/s4-e5-does-fine-tuning-beat-a-good-prompt/` and `episodes/s4-e11-where-your-tuned-model-runs/` (the tuned model and its speed).

Branch `s6`.

## Names

| | Value |
|---|---|
| Episode code | S6 E8 |
| Title | Self-hosting an open model: when it costs less than an API |
| Hub slug | `self-hosting` |
| Deck file | `bk-s6-e8-self-hosting-v1.pdf` |
| Hub format | `explainer` |

## The argument

An open model is free to download. The machine it runs on is not, and it charges by the hour
whether or not anyone is asking.

- **An API charges for use. A GPU charges for time.** So the question is volume.
- **Halvard is far too small:** 20,250 messages a month, and break-even is about 3.7 million.
- **Against a cached prompt there is no break-even at all** on one machine: it would be full first.
- **Money is one reason among several.** Data that may not leave is a good one.

## Teach before results

**Terms to define:** open model, self-hosting, always on, break-even volume.

**The sum, stepped through:**

| Step | Figure |
|---|---|
| Machine, an hour | USD 0.55 (0.35 GPU, list price; 0.20 host, assumed) |
| Hours in a month | 730 |
| Always on, a month | USD 401.50 |
| The API, for 20,250 messages | USD 2.20 |
| 401.50 divided by 2.20 | about **183 times** Halvard's volume |

## Evidence

| Figure | What it measures | Source, in `results.json` |
|---|---|---|
| USD 2.2, 0.77, 401.5 | A month at Halvard's volume: API, GPU by the hour, GPU always on | `api_usd.definitions`; `rented_by_the_hour_usd`; `always_on_usd` |
| 3,698,721 | Messages a month to break even, against the 947-token prompt | `break_even_messages.definitions` |
| 183x | That, as a multiple of Halvard's volume | `break_even_over_halvard.definitions` |
| 10,625,337 | The most one machine could answer in a month | `capacity_a_month` |
| 247.3 seconds | Per 1,000 messages, tuned 0.6B model on a T4, measured in S4 | `seconds_per_1000` |

## Slide ideas

1. **"The model is free. Let's host our own."**
2. **Two meters:** one counts messages, one counts hours.
3. **The sum,** stepped through.
4. **Prediction:** "How many times Halvard's volume before the GPU is cheaper?"
5. **Reveal:** the chart; 183 times.
6. **What about renting for an hour?** Cheap, if answers can wait for a batch.
7. **The cost not on the chart:** one day of upkeep is more than twenty years of this API bill.
8. **Good reasons to host your own:** data that may not leave, no connection, hardware you already own.
9. **The rule.**
10. **Series map** (last slide), E8 marked.

## For leaders

**Ask your team:** "Are we hosting this to save money, or for a reason we can name?"

## Decision rule (proposed)

**"Compare an always-on machine with your real monthly API bill. If the bill is less than the rent, host your own only for another reason: data that may not leave, no connection, or hardware you already own."**

## Next

E9, Switching costs: what it costs to change AI model or provider.

## Careful with

- **It compares one cheap API with one small tuned model.** Against a dearer API, break-even comes much sooner.
- **The host price is assumed;** the GPU price is a list price for one region.
- **The speed is for batches,** not live answers.
- **The hour's rental leaves out start-up time.** Do not present 0.77 as cheaper than the API.
- **Halvard and its business inputs are invented:** staff cost, minutes, volumes, build and upkeep days, the cost of a mistake. Token use and quality are measured. Label each.
- **Show ratios and break-even points first.** Provider prices date quickly; when one is shown, add "list price, 29 December 2026".

## From practice

_Brendan to add one anonymised line from his own practice._
