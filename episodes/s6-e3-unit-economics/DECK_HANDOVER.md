# S6 E3 deck handover: Unit economics

For the content agent. A calculation over usage this course already recorded, with no new model calls. There is no pre-registered claim, because the results it draws on were known first: do not write "claim held".

## Sources of truth

- `episodes/s6-e3-unit-economics/README.md` (result, tables, limits) and `episodes/s6-e3-unit-economics/results/results.json`.
- Chart: `episodes/s6-e3-unit-economics/results/charts/s6-e3-unit-economics-slide.svg`.
- `season6/rates.yaml` (dated list prices, with sources) and `season6/case/assumptions.yaml` (every invented input, with a low and a high).
- `episodes/s5-e1-agents-or-pipelines/` and `episodes/s5-e11-human-in-the-loop/` (the 236 cases and their outcomes).

Branch `s6`.

## Names

| | Value |
|---|---|
| Episode code | S6 E3 |
| Title | Unit economics: the cost of each completed task |
| Hub slug | `unit-economics` |
| Deck file | `bk-s6-e3-unit-economics-v1.pdf` |
| Hub format | `explainer` |

## The argument

A cost per token, or per call, says nothing about whether the work got done. The number to manage is
the cost of one task finished correctly.

- **The model is a small fraction of a penny a case.** Staff time and mistakes are the cost.
- **Cheapest per case is not cheapest per result.** The pipeline costs GBP 4.69 a case against 5.36
  for the agent with rules in code, but it settles fewer cases. Per resolved case it is 7.38
  against 5.80.

## Teach before results

**The formula, in words:** (model + people + mistakes) for every case, divided by the cases finished
correctly.

**One system stepped through:** the pipeline on 236 cases.

| Step | Figure |
|---|---|
| Resolved correctly | 150 |
| Passed to a person who should not have been needed | 77 |
| Passed to a person because the policy says so | 27 |
| Decided wrongly | 9 |
| Cost of everything, per case | GBP 4.69 |
| Divided by the share resolved (64%) | **GBP 7.38** |

The 27 are inside the 150: escalating is the right answer for them, and still takes staff time.

## Evidence

| Figure | What it measures | Source, in `results.json` |
|---|---|---|
| 10.20, 4.69, 8.83, 5.36 | GBP a case: by hand, pipeline, agent, agent with rules in code | `by_hand.total`; `warranty/pipeline.total`; `warranty/agent.total`; `warranty/agent-rules.total` |
| 10.63, 7.38, 10.07, 5.80 | GBP a resolved case, same order | `by_hand.per_resolved`; `warranty/pipeline.per_resolved`; `warranty/agent.per_resolved`; `warranty/agent-rules.per_resolved` |
| 0.0001, 0.0004 | GBP of model calls a case: pipeline, agent with rules in code | `warranty/pipeline.model`; `warranty/agent-rules.model` |
| 4.58, 1.48 | Staff minutes a case, same two | `warranty/pipeline.minutes_a_case`; `warranty/agent-rules.minutes_a_case` |
| 2.86, 4.77 | GBP of mistakes a case, same two | `warranty/pipeline.errors`; `warranty/agent-rules.errors` |

## Slide ideas

1. **"It costs a fraction of a penny a call."** To do what?
2. **From call to case to result:** three nested boxes.
3. **What goes in the top line:** model, people, mistakes.
4. **The pipeline, stepped through.**
5. **Prediction:** "The pipeline is cheaper per case. Is it cheaper per resolved case?"
6. **Reveal:** the chart. No: 7.38 against 5.80.
7. **Where the money is:** the model line, too thin to draw.
8. **The formula,** to copy.
9. **The rule.**
10. **Series map** (last slide), E3 marked.

## For leaders

**Ask your team:** "What does one finished, correct task cost us, people included?"

## Decision rule (proposed)

**"Divide the whole cost by the pieces of work finished correctly. A cost per call or per token cannot tell you whether a system is worth running."**

## Next

E4, The cost of errors and human review.

## Careful with

- **"By hand" is assumed, not measured:** 18 minutes and 4% wrong. Say so on the chart slide.
- **This is running cost only.** Build and upkeep come in E6, and E11 shows they change the answer. Do not say the agent "wins" the season.
- **The answer depends on the cost of a mistake** (GBP 75 here). E4 is about that.
- **Halvard and its business inputs are invented:** staff cost, minutes, volumes, build and upkeep days, the cost of a mistake. Token use and quality are measured. Label each.
- **Show ratios and break-even points first.** Provider prices date quickly; when one is shown, add "list price, 29 December 2026".

## From practice

_Brendan to add one anonymised line from his own practice._
