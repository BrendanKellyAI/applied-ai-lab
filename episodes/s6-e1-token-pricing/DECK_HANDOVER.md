# S6 E1 deck handover: Token pricing

For the content agent. A calculation over usage this course already recorded, with no new model calls. There is no pre-registered claim, because the results it draws on were known first: do not write "claim held".

## Sources of truth

- `episodes/s6-e1-token-pricing/README.md` (result, tables, limits) and `episodes/s6-e1-token-pricing/results/results.json`.
- Chart: `episodes/s6-e1-token-pricing/results/charts/s6-e1-token-pricing-slide.svg`.
- `season6/rates.yaml` (dated list prices, with sources) and `season6/case/assumptions.yaml` (every invented input, with a low and a high).
- `season6/usage.json` (token counts for each system; no text).

Branch `s6`.

## Names

| | Value |
|---|---|
| Episode code | S6 E1 |
| Title | Token pricing: what you pay for when you use an AI model |
| Hub slug | `token-pricing` |
| Deck file | `bk-s6-e1-token-pricing-v1.pdf` |
| Hub format | `explainer` |

## The argument

A model bill has several lines at very different prices. Counting tokens does not tell you which
one to look at.

- **Input** is what you send. **Output** is what the model writes, and costs about five times as
  much a token on the model used here.
- **Cached input** is text the provider has just seen. It costs about a tenth of input.
- **Reasoning** is output you pay for and do not see.
- **So the largest count is not the largest cost.** The warranty agent's cached input was 81% of
  its tokens and 21% of its bill. Its output was under 2% of tokens and 23% of the bill.

## Teach before results

**Terms to define:** token (S1 E2, one line), input, cached input, output, reasoning tokens, batch.

**One case stepped through:** the average warranty case with rules in code, the agent's own turns.

| Step | Count |
|---|---|
| Model calls for one case | about 4 |
| Tokens sent, over those calls | 11,877 |
| Of which already in the cache | 10,749 |
| Tokens written | 227 |

Why so many are sent: every call resends the whole conversation so far. Why most are cheap: the
provider has just seen it. The search calls some cases make are extra and are in the bill.

## Evidence

| Figure | What it measures | Source, in `results.json` |
|---|---|---|
| 17%, 81%, 2% | Warranty agent: fresh input, cached input and output, share of tokens | `bills.warranty/agent-rules.share_of_tokens` |
| 44%, 11%, 21%, 23% | Its share of cost: input, the cache write charge, cached input, output | `bills.warranty/agent-rules.share_of_cost` |
| 3.0x, 1.29x, 4.92x | Highest reasoning setting against the lowest: gpt-5.6-terra, claude-sonnet-5, gemini-3.6-flash | `reasoning.gpt-5.6-terra.high_over_lowest`; `reasoning.claude-sonnet-5.high_over_lowest`; `reasoning.gemini-3.6-flash.high_over_lowest` |
| 86%, 67%, 89% | Reasoning, as a share of the output paid for at the highest setting, same order | `reasoning.gpt-5.6-terra.reasoning_share_of_output_at_high`; `reasoning.claude-sonnet-5.reasoning_share_of_output_at_high`; `reasoning.gemini-3.6-flash.reasoning_share_of_output_at_high` |
| 50% | Batch price, as a share of the normal price | `batch_share` |

## Slide ideas

1. **The invoice arrives:** one total. What is in it?
2. **Four lines:** input, cached input, output, reasoning, as a picture of one call.
3. **One warranty case,** stepped through with the counts above.
4. **Prediction:** "81% of the tokens are cached input. What share of the bill?"
5. **Reveal:** the chart; 21%.
6. **The small bar that costs:** output, under 2% of tokens and 23% of cost.
7. **The output you never see:** reasoning, 1.3 to 4.9 times the cost.
8. **Work that can wait:** batch, at half price.
9. **The rule.**
10. **Series map** (last slide), E1 marked.

## For leaders

**Ask your team:** "Which line of our AI bill is the largest, and who has looked?"

## Decision rule (proposed)

**"Ask for the bill split into input, cached input and output before trying to reduce it. The largest count is often not the largest cost."**

## Next

E2, Prompt caching: paying less for repeated text.

## Careful with

- **Input includes the cache write charge** in the chart's cost bars (44% and 11%). OpenAI bills text it stores above the normal input rate.
- **Some costs are ranges.** Before this season the lab did not record how much text was stored. Shares use the upper end.
- **The reasoning figures are Season 1's 120 tasks,** three older models. They compare settings of one model, not models with each other.
- **Images are not in the bill.**
- **Halvard and its business inputs are invented:** staff cost, minutes, volumes, build and upkeep days, the cost of a mistake. Token use and quality are measured. Label each.
- **Show ratios and break-even points first.** Provider prices date quickly; when one is shown, add "list price, 29 December 2026".

## From practice

_Brendan to add one anonymised line from his own practice._
