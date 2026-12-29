# S6 E7 deck handover: Model routing

For the content agent. A calculation over usage this course already recorded, with no new model calls. There is no pre-registered claim, because the results it draws on were known first: do not write "claim held".

## Sources of truth

- `episodes/s6-e7-model-routing/README.md` (result, tables, limits) and `episodes/s6-e7-model-routing/results/results.json`.
- Chart: `episodes/s6-e7-model-routing/results/charts/s6-e7-model-routing-slide.svg`.
- `season6/rates.yaml` (dated list prices, with sources) and `season6/case/assumptions.yaml` (every invented input, with a low and a high).
- `field-notes/s3-e3-leaderboard/` (eight models on the same 520 questions).

Branch `s6`.

## Names

| | Value |
|---|---|
| Episode code | S6 E7 |
| Title | Model routing: sending simple requests to a cheaper model |
| Hub slug | `model-routing` |
| Deck file | `bk-s6-e7-model-routing-v1.pdf` |
| Hub format | `explainer` |

## The argument

A router sends easy questions to a cheap model and hard ones to a dear one. It sounds like free
money. Before building one, work out the most it could gain.

- **Every model already answered every question,** so any router can be replayed from the records.
- **A perfect router,** which knows in advance which answers are wrong, gains 12 to 14 answers in
  520. No real one can match it.
- **A rule you could build,** asking the dear model when the cheap one declines, moved the total by
  2 at most, at 7 to 25 times the cost of the answers.

## Teach before results

**Terms to define:** router, escalate to a bigger model, ceiling (the most anything could gain).

**How the replay works, with claude-sonnet-5-5 as the dear model:**

| Of 520 questions | Count |
|---|---|
| Cheap model right | 461 |
| Cheap model wrong, dear model right | 14 |
| So the most a router could reach | 475 |

The other 45 were wrong with both models. Routing cannot fix those.

## Evidence

| Figure | What it measures | Source, in `results.json` |
|---|---|---|
| 461 of 520 | Handled right by the cheap model alone | `cheap_only.right`; `questions` |
| 462, 465, 461 | Dear model alone: gpt-6.1-sol, claude-sonnet-5-5, claude-opus-5-5 | `routes.gpt-6-1-sol.dear_only.right`; `routes.claude-sonnet-5-5.dear_only.right`; `routes.claude-opus-5-5.dear_only.right` |
| 460, 463, 460 | Asking again when the cheap model declines, same order | `routes.gpt-6-1-sol.when_cheap_declines.right`; `routes.claude-sonnet-5-5.when_cheap_declines.right`; `routes.claude-opus-5-5.when_cheap_declines.right` |
| 473, 475, 474 | Perfect router, same order | `routes.gpt-6-1-sol.perfect.right`; `routes.claude-sonnet-5-5.perfect.right`; `routes.claude-opus-5-5.perfect.right` |
| 29.9x to 36.5x | Answer cost of claude-sonnet-5-5 alone, against the cheap model | `routes.claude-sonnet-5-5.dear_only.answer_cost_to_cheap` |
| 155 | Questions the cheap model declined, all sent on by the rule | `routes.claude-sonnet-5-5.when_cheap_declines.sent_to_dear` |

## Slide ideas

1. **"Send the hard ones to the big model."** How much is that worth?
2. **What a router is.**
3. **The trick:** both models already answered everything, so replay it.
4. **Prediction:** "A router that is never wrong: how many more of 520?"
5. **Reveal:** the chart. 14 at best.
6. **Why so few:** 45 questions beat both models. Name what does fix them: better search, better documents (Season 2).
7. **The rule you could build:** ask again when it declines. 461 to 463.
8. **When a router does pay:** a real gap between models on your own work.
9. **The rule.**
10. **Series map** (last slide), E7 marked.

## For leaders

**Ask your team:** "What is the best this could possibly do for us?"

## Decision rule (proposed)

**"Work out the most a router could gain before building one. If the best possible gain is small, spend the time elsewhere."**

## Next

E8, Self-hosting an open model: when it costs less than an API.

## Careful with

- **One task, where the models scored close together.** Do not say routing never pays.
- **This tests routing for quality.** Halvard already uses the cheap model. A firm on a dear model saves by switching down, which needs no router here.
- **Google's models are left out:** a different judge scored them.
- **The cost multiples cover answers only,** not the search step.
- **No verdict on providers.** This is not a leaderboard.
- **Halvard and its business inputs are invented:** staff cost, minutes, volumes, build and upkeep days, the cost of a mistake. Token use and quality are measured. Label each.
- **Show ratios and break-even points first.** Provider prices date quickly; when one is shown, add "list price, 29 December 2026".

## From practice

_Brendan to add one anonymised line from his own practice._
