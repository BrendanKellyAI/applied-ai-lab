# Season 6: AI economics, episode guide

Status: **approved by Brendan, 29 December 2026** (titles, prices shown in S6 only, volumes). Every episode is done, E2's paid run included, with a deck handover for each.

**Subtitle (proposed):** What AI really costs, and how to tell whether it pays

**Role in the series:** the second leadership season. S3 chose Halvard's use cases, S4 and S5 built and measured them, and all three left the money to this season. S6 prices what was built.

**The season in one line:** the model bill is the easiest cost to see and often the smallest one that matters; judge AI by the cost of a finished, correct piece of work.

**Title rule:** as S5. Lead with the topic a learner would search for, then say plainly what the episode covers.

## Episode guide

| Ep | Title | Tag | Question it answers | Read it when | Builds on |
|---|---|---|---|---|---|
| E0 | Season 6 intro: AI economics | | What will this season help you decide? | You are starting out | S3, S4, S5 |
| E1 | Token pricing: what you pay for when you use an AI model | Calculation | What are you paying for: input, cached input, output, reasoning, images? | The first invoice arrives | S1 E2, E10, E11 |
| E2 | Prompt caching: paying less for repeated text | Experiment | When does repeated text get cheaper, and does the saving survive real traffic? | Your prompts are long and repeated | E1, S4 E2, E3 |
| E3 | Unit economics: the cost of each completed task | Calculation | What does one correct outcome cost, not one call? | Someone quotes a cost per token | E1, S5 E1 |
| E4 | The cost of errors and human review | Calculation | When is the more expensive system the cheaper one? | A cheap option makes more mistakes | E3, S3 E4, S5 E9, E11 |
| E5 | AI cost forecasting: from a pilot to a monthly budget | Calculation | How far out will your estimate be, and what limits the damage? | Finance asks for next year's number | E1, E3, S5 estimates |
| E6 | Total cost of ownership: build, run and maintain | | What does the system cost over three years, beyond the model? | A business case shows only API costs | E3, E5, S3 E8 |
| E7 | Model routing: sending simple requests to a cheaper model | Calculation | How much could routing save, and what is the most it could gain? | Someone proposes a router, or a bigger model | E3, S3 E3, E7 |
| E8 | Self-hosting an open model: when it costs less than an API | Calculation | At what volume does your own GPU cost less? | Someone says "let's host our own" | E6, S4 E5, E11 |
| E9 | Switching costs: what it costs to change AI model or provider | Calculation | What does it cost to move, and what does it cost to stay? | A provider changes a price or retires a model | S2 E12, S3 E9 |
| E10 | AI vendor pricing: per token, per seat or per outcome | | Which pricing model puts the risk on whom? | You are comparing build with buy | E3, E6, S3 E8 |
| E11 | The AI business case: costs, payback and when to stop | Decision | Does it pay, and which assumption would change the answer? | You are asking for budget | Whole season, S3 E10 |
| E12 | Season 6 recap: decision rules for AI costs | Recap | What are the season's decision rules? | You need the whole season on one page | Whole season |

**Tags.** *Calculation* means arithmetic over usage already recorded in this repo: no new calls, and no "claim held", because the results were known before the season was planned. *Experiment* means new calls with a pre-registration. E2 is the only one.

## Four acts

- **Read the bill:** E1 to E2
- **Price the outcome:** E3 to E6
- **Lower the cost:** E7 to E9
- **Make the case:** E10 to E11

## Slugs

Folders are `episodes/s6-e<N>-<slug>/`; decks are `bk-s6-e<N>-<slug>-v1.pdf`.

| Ep | Slug | Ep | Slug |
|---|---|---|---|
| E0 | `season-intro` | E7 | `model-routing` |
| E1 | `token-pricing` | E8 | `self-hosting` |
| E2 | `prompt-caching` | E9 | `switching-costs` |
| E3 | `unit-economics` | E10 | `vendor-pricing` |
| E4 | `cost-of-errors` | E11 | `business-case` |
| E5 | `cost-forecasting` | E12 | `recap` |
| E6 | `total-cost-of-ownership` | | |

## Running case: should Halvard Home fund it?

Halvard's finance director has seen the Season 3 strategy and the Season 5 agent, and asks one question: what does it cost, and does it pay? Three systems this course has already measured go through every episode.

| System | Measured in | Volume a month (S3, invented) |
|---|---|---|
| Message triage | S4: 587 of 600 by prompt, 592 by a tuned 0.6B model | 20,250 written contacts (45% of 45,000; the rest are phone calls) |
| Reply drafts from the library | S2, S3: 461 of 520 questions handled right | 9,000 contacts |
| Warranty case agent | S5: 207 of 236 resolved, 218 with rules in code | 3,200 claims |

S5 E1 used 20,000 warranty cases a month as a stand-alone example. S6 uses S3's 3,200, so the firm stays consistent. S5's ratios and break-even are per case and do not change.

**New invented inputs**, fixed and committed before any result is computed: staff cost per minute, minutes per contact and per escalation, cost of a wrong refund, build and maintenance days, and discount rate. Every one is labelled invented and can be replaced by the reader's own.

## Episode notes

Each episode's README has its result, decision rule and limits. Halvard's business inputs are invented.

- **[E1](../episodes/s6-e1-token-pricing/README.md):** one bill, line by line. Cached input was 81% of the warranty agent's tokens and 21% of its cost.
- **[E2](../episodes/s6-e2-prompt-caching/README.md):** Season 4's 1,193-token prompt cost a third of its 947-token one. The saving held for repeats 25 minutes apart and was gone at 35.
- **[E3](../episodes/s6-e3-unit-economics/README.md):** the agent with rules in code costs GBP 5.80 per resolved case, the pipeline 7.38. The model is a fraction of a penny of either.
- **[E4](../episodes/s6-e4-cost-of-errors/README.md):** the pipeline becomes the cheaper system once a mistake costs more than about GBP 49.
- **[E5](../episodes/s6-e5-cost-forecasting/README.md):** estimates from an experiment's own pilot were within 13%; the others ran from 0.4 to 1.7 times.
- **[E6](../episodes/s6-e6-total-cost-of-ownership/README.md):** a worked three-year sheet. Model calls are under 0.3% of the total for all three systems.
- **[E7](../episodes/s6-e7-model-routing/README.md):** even a perfect router gains 12 to 14 answers in 520.
- **[E8](../episodes/s6-e8-self-hosting/README.md):** an always-on GPU breaks even at about 183 times Halvard's volume.
- **[E9](../episodes/s6-e9-switching-costs/README.md):** none of the three recorded switches saves money, and one switch costs GBP 2,400 against a model bill of 6.25 a month.
- **[E10](../episodes/s6-e10-vendor-pricing/README.md):** who carries which risk under each pricing model, with the cost of building as the yardstick.
- **[E11](../episodes/s6-e11-business-case/README.md):** fund triage and reply drafts; do not fund the warranty agent yet. The simpler pipeline passes on the same claims, and a handful of errors in 236 separates them.
- **E0** and **E12** have no experiment: their handovers are [the intro](deck-handovers/s6-e0-season-intro.md) and [the recap](deck-handovers/s6-e12-recap.md). E1 to E11 each have a `DECK_HANDOVER.md` beside their README.
- **Every episode:** the decision rule must stand alone for readers who arrive from a share or search.

## Tools readers keep

- **Cost calculator:** `lab economics cost` for one task's model bill; `lab economics case` for the whole case, on their own sheet.
- **[Assumptions sheet](case/assumptions.yaml):** every input, its value, its source or "invented", and the date.
- **[One-page business case template](business-case-template.md).**
- **[Economics card](economics-card.md):** every rule, its evidence and a question for your team.

## Code

The package is `src/lab/economics/`, with tests and no new dependencies.

| Part | What it does | Used by |
|---|---|---|
| Rates and assumptions | Loads dated rates and Halvard's inputs; refuses a missing value | All |
| Usage reader | Reads tokens, cached tokens and latency from the recorded logs | E1 to E5 |
| Unit cost | Cost per call, case and resolved case, with staff time and errors | E3, E4 |
| Forecast | Estimate against actual, and a monthly range | E5 |
| Ownership and break-even | Three-year cost; API against GPU by volume | E6, E8 |
| Router replay | Any routing rule over S3's recorded answers | E7 |
| Business case | Payback and sensitivity | E11 |
| Cache gap runner | The one paid run | E2 |

**Usage table.** S5's committed logs do not hold cached tokens per turn; only a local response cache does. [usage.json](usage.json) keeps the counts, with no text, so anyone can reproduce E1, E3 and E4.

**Cache writes.** OpenAI bills text it stores above the normal input rate. The lab did not record that count before this season, so earlier costs are shown as ranges. It is recorded now.

## Models and spend

- One paid run, E2, on `gpt-6-luna`: 320 calls, about 380,000 input tokens, USD 0.037, in 35 minutes ([estimate](../episodes/s6-e2-prompt-caching/ESTIMATE.md)).
- No expensive model is called. E7 reuses S3's recorded answers.
- No GPU job. E8 uses S4's recorded times.

## Boundaries with other seasons

| S6 episode | Other season | Split |
|---|---|---|
| E1, E2, E7 | S13 Performance and cost | S6 asks whether it pays; S13 covers how to engineer caching, latency and inference. |
| E6, E10 | S3 Strategy | S3 E8 set who should own each layer; S6 prices it. |
| E6 | S9 AI teams | S6 counts people's time; S9 covers roles and hiring. |
| E4 | S8 Evaluation | S6 prices errors; S8 covers how to measure them. |
| E11 | S12 Delivery | S6 makes the case; S12 delivers it. |

**Out of scope (proposed):** the Amazon Bedrock adapter the first build spec listed as optional for this season. It needs a cloud account and adds no lesson; E10 covers managed access as a pricing model.

## Decisions made (29 December 2026)

1. **Episodes:** the list, titles and slugs above are approved.
2. **Showing prices.** The repo's rule is that published results never include prices, only ratios. This season cannot show payback without money. Approved: provider rates live in one dated file with sources, in S6 only; Halvard's own costs are shown in pounds and marked invented; decks lead with ratios and break-even volumes, which last longer than prices.
3. **Volume:** 3,200 warranty cases a month, from S3.

## Build order

1. [Rates](rates.yaml) and [assumptions](case/assumptions.yaml), committed before any result (Gate 1).
2. The economics package and usage export, with tests.
3. E1, E3, E4 and E5; then E2's pre-registration, estimate and run (Gate 2).
4. E7, E8 and E9; E6 and E10; then E11, E12 and E0.
