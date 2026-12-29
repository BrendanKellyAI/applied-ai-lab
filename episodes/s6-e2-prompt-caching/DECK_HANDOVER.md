# S6 E2 deck handover: Prompt caching

For the content agent. The season's one experiment: 160 prompts, each sent once and sent again after 1, 10, 25 or 35 minutes, on `gpt-6-luna`. Pre-registered; the claim held.

## Sources of truth

- `episodes/s6-e2-prompt-caching/README.md`, `PREREGISTRATION.md` (no amendments) and `ESTIMATE.md`.
- `episodes/s6-e2-prompt-caching/results/results.json` and `results/run/` (every call's counts).
- Charts: `results/charts/s6-e2-gaps-slide.svg` (the run) and `results/charts/s6-e2-recorded-slide.svg` (Season 4's prompts).
- `season6/rates.yaml` (prices and the documented 30 minutes).

Branch `s6`.

## Names

| | Value |
|---|---|
| Episode code | S6 E2 |
| Title | Prompt caching: paying less for repeated text |
| Hub slug | `prompt-caching` |
| Deck file | `bk-s6-e2-prompt-caching-v1.pdf` |
| Hub format | `field_note` |

## The argument

If you send the same instructions with every request, the provider can keep them and charge you
less. When does that work, and for how long?

- **Only long prompts qualify.** Below 1,024 tokens there is no saving. Season 4's 1,193-token
  prompt cost a third of its 947-token one.
- **Only for a while.** All 40 repeats were cheap at 1, 10 and 25 minutes. None was at 35.
- **So it depends on your traffic.** A busy desk keeps the saving. A quiet one loses it, and pays
  a charge for storing text nobody reads back.

## Teach before results

**Terms to define:** prompt caching, shared prefix (the part that is the same every time, at the
start), cache write.

**Why the order matters:** the provider matches from the first word. One changed word at the start
and nothing after it counts as repeated. Put what never changes first and the customer's message
last.

## One pair stepped through

| | Waited 25 minutes | Waited 35 minutes |
|---|---|---|
| First send | 1,157 tokens, 0 from the cache | 1,252 tokens, 0 from the cache |
| Second send, a different message | 1,155 tokens, **1,105 from the cache** | 1,274 tokens, **0 from the cache** |

Pairs `20261229134835-0002` and `-0003` in `results/run/pairs.jsonl`.

## Setup before results

| | |
|---|---|
| Prompts | 160, each with its own reference number at the start so none could use another's cache |
| Gaps | 1, 10, 25 and 35 minutes, 40 prompts each |
| Claim | At 1, 10 and 25 minutes, at least 90% read from the cache |
| 35 minutes | Past the documented 30; no prediction made |

## Evidence

| Figure | What it measures | Source, in `results.json` |
|---|---|---|
| 40, 40, 40, 0 of 40 | Read from the cache after 1, 10, 25 and 35 minutes | `after_a_gap.gaps.1.read_from_cache`; `after_a_gap.gaps.10.read_from_cache`; `after_a_gap.gaps.25.read_from_cache`; `after_a_gap.gaps.35.read_from_cache` |
| 91% to 100%; 0% to 9% | 95% intervals: at 25 minutes; at 35 | `after_a_gap.gaps.25.low`; `after_a_gap.gaps.25.high`; `after_a_gap.gaps.35.low`; `after_a_gap.gaps.35.high` |
| 0.22x, 0.23x, 0.23x, 1.00x | Cost of the second send against the first, same order | `after_a_gap.gaps.1.second_cost_to_first`; `after_a_gap.gaps.10.second_cost_to_first`; `after_a_gap.gaps.25.second_cost_to_first`; `after_a_gap.gaps.35.second_cost_to_first` |
| 0.41x, 0.33x, 0.66x | Season 4's prompts of 308, 1,193 and 4,654 tokens, against the 947-token one | `back_to_back.one-line.cost_to_definitions`; `back_to_back.unsure.cost_to_definitions`; `back_to_back.32-examples.cost_to_definitions` |
| 0%, 92% | Read from the cache: the 947-token and the 1,193-token prompt | `back_to_back.definitions.cached_share`; `back_to_back.unsure.cached_share` |

## Slide ideas

1. **The longer prompt cost less.** 1,193 tokens at a third of the price of 947. Why?
2. **What caching is:** the provider keeps the part you repeat.
3. **Two conditions:** long enough, and the same from the first word.
4. **But those calls ran back to back.** A real desk has gaps.
5. **The test:** 160 prompts, four waits.
6. **One pair,** stepped through.
7. **Prediction:** "After 25 minutes, how many of 40 are still cheap? After 35?"
8. **Reveal:** the gaps chart. 40, 40, 40, 0.
9. **Busy desk, quiet desk:** a message every two minutes keeps it; one an hour never does, and pays for storage.
10. **The rule.**
11. **Series map** (last slide), E2 marked.

## For leaders

**Ask your team:** "How far apart are our calls, and does our saving survive a quiet hour?"

## Decision rule (proposed)

**"Put the text that never changes first, get it past the provider's minimum length, and check how far apart your calls are. Under 30 minutes, count on the saving. Over it, do not put it in the budget."**

## Next

E3, Unit economics: the cost of each completed task.

## Careful with

- **One provider, one model, one afternoon.** Other providers have other rules; Anthropic, for example, needs caching to be asked for.
- **The 40 pairs at a gap ran at about the same time.** The intervals do not cover other days.
- **Do not say "30 minutes exactly".** Nothing was tested between 25 and 35.
- **Not tested:** whether each reuse restarts the clock.
- **The back-to-back table is recorded data,** not part of the claim.
- **Halvard and its business inputs are invented:** staff cost, minutes, volumes, build and upkeep days, the cost of a mistake. Token use and quality are measured. Label each.
- **Show ratios and break-even points first.** Provider prices date quickly; when one is shown, add "list price, 29 December 2026".

## From practice

_Brendan to add one anonymised line from his own practice._
