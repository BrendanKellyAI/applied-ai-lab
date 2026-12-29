# S6 E4 deck handover: The cost of errors and human review

For the content agent. A calculation over usage this course already recorded, with no new model calls. There is no pre-registered claim, because the results it draws on were known first: do not write "claim held".

## Sources of truth

- `episodes/s6-e4-cost-of-errors/README.md` (result, tables, limits) and `episodes/s6-e4-cost-of-errors/results/results.json`.
- Chart: `episodes/s6-e4-cost-of-errors/results/charts/s6-e4-cost-of-errors-slide.svg`.
- `season6/rates.yaml` (dated list prices, with sources) and `season6/case/assumptions.yaml` (every invented input, with a low and a high).
- `episodes/s5-e9-agent-harness/` and `episodes/s5-e11-human-in-the-loop/` (the arms).

Branch `s6`.

## Names

| | Value |
|---|---|
| Episode code | S6 E4 |
| Title | The cost of errors and human review |
| Hub slug | `cost-of-errors` |
| Deck file | `bk-s6-e4-cost-of-errors-v1.pdf` |
| Hub format | `decision_framework` |

## The argument

Two systems do the same work. One asks people more and errs less. Which is cheaper? You cannot say
until you know what a mistake costs.

- **When mistakes are free, the agent wins.** GBP 0.59 a case with rules in code, against 1.83 for
  the pipeline.
- **When a mistake costs GBP 150, the pipeline wins.** 7.55 against 10.13.
- **They cross at about GBP 49.** That one number is more use than either total.
- **Taking people out did not save money.** Never asking for approval cost GBP 6.22 a case, asking
  by the policy 5.36.

## Teach before results

**Terms to define:** break-even point, escalation, approval.

**One comparison stepped through,** for 100 cases:

| | Pipeline | Agent, rules in code |
|---|---|---|
| Staff time | GBP 183 | GBP 59 |
| Wrong cases | about 3.8 | about 6.4 |
| So the agent saves GBP 124 of staff time | and makes 2.5 more mistakes | 124 divided by 2.5 is about GBP 49 a mistake |

## Evidence

| Figure | What it measures | Source, in `results.json` |
|---|---|---|
| 9, 26, 15 of 236 | Wrong: pipeline, agent, agent with rules in code | `outcomes.warranty/pipeline.acted_wrongly`; `outcomes.warranty/agent.acted_wrongly`; `outcomes.warranty/agent-rules.acted_wrongly` |
| 1.83, 0.59 | GBP a case when a mistake is free: pipeline, agent with rules in code | `total_by_cost_of_wrong.warranty/pipeline.0`; `total_by_cost_of_wrong.warranty/agent-rules.0` |
| 4.69, 5.36 | The same at GBP 75 a mistake | `total_by_cost_of_wrong.warranty/pipeline.75`; `total_by_cost_of_wrong.warranty/agent-rules.75` |
| 7.55, 10.13 | The same at GBP 150 | `total_by_cost_of_wrong.warranty/pipeline.150`; `total_by_cost_of_wrong.warranty/agent-rules.150` |
| 17.55, 48.66 | Cost of a mistake at which the pipeline becomes cheaper: than the plain agent, than the agent with rules in code | `break_even_cost_of_wrong` |
| 5.36, 4.70, 6.22 | GBP a case at GBP 75: asking by policy, before every refund, never | `total_by_cost_of_wrong.warranty/agent-rules.75`; `total_by_cost_of_wrong.warranty/ask-every.75`; `total_by_cost_of_wrong.warranty/never-ask.75` |

## Slide ideas

1. **Two systems, one job.** One asks more, one errs more.
2. **What a mistake costs:** a visit or refund the policy does not give. Pick a number.
3. **Prediction:** "At what cost per mistake does the careful system become the cheap one?"
4. **Reveal:** the chart; about GBP 49.
5. **The sum,** for 100 cases.
6. **Which side are you on?** GBP 15 and GBP 150, side by side.
7. **Taking people out:** never asking costs more than asking.
8. **How to find your number:** three questions: what was paid out, who fixed it, who left?
9. **The rule.**
10. **Series map** (last slide), E4 marked.

## For leaders

**Ask your team:** "What does one wrong answer cost us, and who pays it?"

## Decision rule (proposed)

**"Estimate what one mistake costs before comparing systems. Then find the cost at which the answer changes, and ask which side of it you are on."**

## Next

E5, AI cost forecasting: from a pilot to a monthly budget.

## Careful with

- **9, 13 and 15 wrong of 236 are close.** Do not say asking every time is proved better than asking by policy.
- **Every mistake has the same cost here.** Real ones do not: a missed safety case is not a wrong refund.
- **S3 E4 set the levels of harm;** this episode only prices them.
- **Halvard and its business inputs are invented:** staff cost, minutes, volumes, build and upkeep days, the cost of a mistake. Token use and quality are measured. Label each.
- **Show ratios and break-even points first.** Provider prices date quickly; when one is shown, add "list price, 29 December 2026".

## From practice

_Brendan to add one anonymised line from his own practice._
