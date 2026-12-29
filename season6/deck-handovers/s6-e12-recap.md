# S6 E12 deck handover: Season 6 recap

For the content agent. No experiment: the season's decision rules and numbers on one page, from the committed results.

## Sources of truth

- `season6/economics-card.md`: every rule, its evidence and its question. **The reader's page for this episode.**
- Chart: `episodes/s6-e11-business-case/results/charts/s6-e12-recap-slide.svg` (`uv run lab economics results`).
- Each episode's `README.md`, `results/results.json` and `DECK_HANDOVER.md`, and `season6/deck-handovers/s6-e0-season-intro.md`.
- `season6/business-case-template.md` and `season6/case/assumptions.yaml`: the tools readers keep.

Branch `s6`.

## Names

| | Value |
|---|---|
| Episode code | S6 E12 |
| Title | Season 6 recap: decision rules for AI costs |
| Hub slug | `recap` |
| Deck file | `bk-s6-e12-recap-v1.pdf` |
| Hub format | `recap` |

## The argument

The season began with the price of a token and ended with a decision. In between, the token bill all
but vanished.

- **Model calls were under 0.3%** of the three-year cost of each system (E6).
- **People, upkeep and mistakes decided it** (E3, E4, E6).
- **Most ways to cut the token bill were not worth the effort at this size:** a router (E7), our own
  GPU (E8), a new provider (E9). Caching was free and worked, for calls under 30 minutes apart (E2).
- **Two systems funded, one not yet, and a simpler one that passes** (E11).

## The season in numbers

| Figure | What it measures | Source |
|---|---|---|
| 81% and 21% | Cached input: share of the warranty agent's tokens, and of its cost | E1 `results.json` |
| 40 and 0 of 40 | Repeats still cheap after 25 and 35 minutes | E2 `results.json` |
| GBP 7.38 and 5.80 | Per resolved case: pipeline, agent with rules in code | E3 `results.json` |
| GBP 49 | Cost of a mistake above which the pipeline is cheaper | E4 `results.json` |
| 0.95 to 1.13 | Actual against estimate, from an own pilot | E5 `results.json` |
| 0.26% | Model calls' largest share of any system's three-year cost | E6 `results.json` |
| 12 to 14 of 520 | The most a router could gain | E7 `results.json` |
| 183 times | Halvard's volume, for a GPU to break even | E8 `results.json` |
| GBP 2,400 and 6.25 | One switch, and the monthly model bill | E9 `results.json` |
| GBP 0.43 | Own cost of one finished reply draft | E10 `results.json` |
| 2.6, 7.8, 85.4 months | Payback: triage, drafts, warranty agent | E11 `results.json` |

## Two answers that look like they disagree

E3 says the agent is cheaper per resolved case. E11 funds the pipeline and not the agent. Both are
right. E3 divides by the cases each system settles alone, and leaves out build and upkeep. In E11 a
case handed to a person still gets finished, so what counts is the total cost, and the agent's
extra mistakes cost more than the staff time it saves. **The number you divide by decides the
answer: choose it before you calculate.**

## Every rule

Copy the rules from `season6/economics-card.md` as they stand, one per episode, E1 to E11, each
with its evidence and question. E12 adds none.

## What S6 leaves to later seasons

| S6 | Leaves to |
|---|---|
| E4, E11 | S8: measuring error rates well enough to decide |
| E6 | S9: who does the upkeep |
| E11 | S12: delivering what was funded |
| E1, E2, E7 | S13: engineering lower cost and latency |

## Slide ideas

1. **"What does AI cost?"** The question the season opened with.
2. **The token bill,** shrinking as each cost is added beside it: people, mistakes, upkeep.
3. **Prediction:** "What share of three years' cost was the model?"
4. **Reveal:** under 0.3%.
5. **Four ways to cut the bill:** caching worked; a router, a GPU and a switch were not worth it at this size.
6. **The decision:** the recap chart.
7. **Two answers that look like they disagree:** what you divide by.
8. **The rules,** grouped by act.
9. **The card,** to download.
10. **Run your own:** the calculator and the sheet.
11. **What comes later,** from the table above.
12. **Series map** (last slide), E12 marked.

## For leaders

**Ask your team:** "What does one finished, correct piece of work cost us, and what does a mistake cost?"

## Decision rule (proposed)

The season's in one: **"Judge AI by the cost of a finished, correct piece of work, not by the price of a token."**

## Next

Season 7.

## Careful with

- **"Under 0.3%" is for the cheapest models at modest volume,** beside invented staff costs. High volume, long documents or dear models change it.
- **One claim was tested this season (E2's), and it held.** The rest are calculations; do not tally them as claims.
- **The pipeline comparison came after the agent failed.** Say so.
- **Halvard and its business inputs are invented:** staff cost, minutes, volumes, build and upkeep days, the cost of a mistake. Token use and quality are measured. Label each.
- **Show ratios and break-even points first.** Provider prices date quickly; when one is shown, add "list price, 29 December 2026".

## From practice

_Brendan to add one anonymised line from his own practice._
