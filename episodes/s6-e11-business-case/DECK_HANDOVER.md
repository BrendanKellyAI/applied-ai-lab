# S6 E11 deck handover: The AI business case

For the content agent. The season's decision episode: does each system pay, under a rule and inputs committed before any result? A calculation; no new model calls.

## Sources of truth

- `episodes/s6-e11-business-case/README.md` (result, tables, limits) and `episodes/s6-e11-business-case/results/results.json`.
- Chart: `episodes/s6-e11-business-case/results/charts/s6-e11-business-case-slide.svg`.
- `season6/rates.yaml` (dated list prices, with sources) and `season6/case/assumptions.yaml` (every invented input, with a low and a high).
- `season6/business-case-template.md` (the reader's tool).
- `episodes/s5-e1-agents-or-pipelines/` (the pipeline).

Branch `s6`.

## Names

| | Value |
|---|---|
| Episode code | S6 E11 |
| Title | The AI business case: costs, payback and when to stop |
| Hub slug | `business-case` |
| Deck file | `bk-s6-e11-business-case-v1.pdf` |
| Hub format | `decision_framework` |

## The argument

Everything the season priced goes into one page and one question: do we fund it?

- **Triage: fund.** Pays back in 2.6 months.
- **Reply drafts: fund.** Pays back in 7.8 months.
- **The warranty agent: not yet.** It saves the most staff time and gives about half of it back in
  mistakes. Payback is 85 months against a limit of 18.
- **A simpler system passes.** The fixed pipeline on the same claims pays back in 13.7 months: it
  hands more to people and makes fewer costly mistakes.
- **"Not yet" comes with a next step:** measure the mistakes, the agent's and people's, on more
  cases.

## Teach before results

**Terms to define:** payback, net present value (what future money is worth today, less what you
spend), sensitivity check.

**The rule, shown before any figure:** pay back within 18 months; net present value above zero over
three years; still above zero in at least 80% of checks, where each input is set to its low and
then its high.

## One case stepped through

**The warranty agent, one month, GBP:**

| | |
|---|---|
| Staff time saved and put to use | 8,457 |
| Extra mistakes, against work by hand | -4,523 |
| Upkeep, model changes, platform | -3,300 |
| Model calls | -1 |
| **Net** | **632** (rounded) |
| Build: 54,000 divided by 632 | **85 months** |

## Evidence

| Figure | What it measures | Source, in `results.json` |
|---|---|---|
| 2.6, 7.8, 85.4 months | Payback: triage, drafts, warranty agent | `systems.triage.payback_months`; `systems.drafts.payback_months`; `systems.warranty.payback_months` |
| GBP 101,927, 74,429, -33,738 | Net present value, same order | `systems.triage.net_present_value`; `systems.drafts.net_present_value`; `systems.warranty.net_present_value` |
| 100%, 97%, 21% | Checks that stay above zero, same order | `systems.triage.share_of_checks_positive`; `systems.drafts.share_of_checks_positive`; `systems.warranty.share_of_checks_positive` |
| 13.7 months, GBP 71,951, 82% | The pipeline on the same claims: payback, value, checks | `warranty_options.warranty/pipeline` |
| 9 against 15 of 236 | Wrong: pipeline, agent | `warranty_options.warranty/pipeline.wrong_of_236`; `warranty_options.warranty/agent-rules.wrong_of_236` |
| 13 and 11 | Most wrong cases at which the agent has positive value, and passes the whole rule | `warranty_errors` |
| 3.9% to 10.2% | The agent's error rate, 95% interval | `warranty_errors.rate` |

## Slide ideas

1. **"Does it pay?"** Three systems, one finance director.
2. **The rule first,** before any figure.
3. **Prediction:** "Which of the three will be funded?" (E0 asked it.)
4. **Reveal:** triage and drafts yes, the agent not yet.
5. **The agent's month,** stepped through: 8,457 saved, 4,523 given back.
6. **The one assumption:** the sensitivity chart; errors made by hand matter most, and nobody has measured them.
7. **The simpler system passes:** pipeline and agent side by side.
8. **How sure?** 15 wrong of 236; 11 would pass. Measure before building.
9. **When to stop:** write it with the approval.
10. **The template,** to download, and the rule.
11. **Series map** (last slide), E11 marked.

## For leaders

**Ask your team:** "What result would make us stop?"

## Decision rule (proposed)

**"Fix the rule before the numbers, show the one assumption that would change the answer, and treat 'not yet' as a result."**

## Next

E12, Season 6 recap: decision rules for AI costs.

## Careful with

- **The pipeline and the error check were added after the agent failed.** Say "we then checked", and do not present them as planned.
- **The pipeline passes narrowly** (82% against 80%), and 9 against 15 is a small difference on 236 cases. Do not say it is proved better.
- **The pipeline is given the agent's build cost,** which probably overstates it.
- **Season 5's cases include more hard ones than a normal month.** The agent's error rate is probably overstated.
- **E3 showed the agent cheaper per resolved case.** Both are true: E3 leaves out the build and upkeep, and divides by cases settled; here each case handed on is still finished by a person. Explain it if you show both.
- **Halvard and its business inputs are invented:** staff cost, minutes, volumes, build and upkeep days, the cost of a mistake. Token use and quality are measured. Label each.
- **Show ratios and break-even points first.** Provider prices date quickly; when one is shown, add "list price, 29 December 2026".

## From practice

_Brendan to add one anonymised line from his own practice._
