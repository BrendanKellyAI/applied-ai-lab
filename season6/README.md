# Season 6: AI economics, episode guide

Status: **approved by Brendan, 29 December 2026** (titles, prices shown in S6 only, volumes). The code is being built.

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

Figures marked "first look" are quick sums made while planning, to check that each episode has something to say. They are recomputed and tested in the build.

- **E1:** one bill, line by line, from recorded calls. Output and reasoning tokens cost more than input; S1 E10 has reasoning tokens to show it. Includes batch discounts, checked against provider pages at build time.
- **E2:** first look: S4's 1,193-token triage prompt cost about a third of its 947-token one, because 91% of the longer prompt was billed at the cached rate and none of the shorter one was. Those calls ran back to back. The experiment tests what a real desk would see: the same prefix sent again after gaps from seconds to 30 minutes.
- **E3:** cost per call, per case, then per resolved case, with staff time added. First look: the agent's model cost per case is a small fraction of a penny, so staff minutes decide the answer.
- **E4:** adds the cost of wrong outcomes. Pipeline against agent (S5 E1), rules in code (E9), and approvals (E11: never asking used 210 human minutes against 70).
- **E5:** S5 recorded an estimate before each run and the actual after it. E1 used under half its estimate; E4's pilot read 1.3 times its own. Shows the spread, then budgets as ranges with caps.
- **E6:** teaching deck with a worked three-year sheet: build, evaluation, maintenance, model changes, review time, model bill.
- **E7:** S3 E3 ran eight models on the same 520 questions, so a router can be replayed answer by answer. First look: even a perfect router between the cheapest model and a top one gains about 10 answers in 520. Rule: work out the ceiling before building the router.
- **E8:** S4 measured GPU and laptop speed for the tuned model. First look: at 45,000 messages a month Halvard is about 50 to 150 times below break-even for an always-on GPU, at assumed rental rates. Also covers what changes the answer: volume, dearer models, data that may not leave, spare hardware.
- **E9:** S3 E9 switched provider and version: totals barely moved, 18 to 41 answers changed, and cost per item rose 1.8 to 3.4 times. S2 E12 covers re-embedding. Staying has a price too: a provider can change its rates.
- **E10:** teaching deck: the same case priced three ways, with who carries the risk of volume, of errors and of long cases. Names pricing models, not a ranking of vendors.
- **E11:** the case for all three systems, with payback, a sensitivity chart, and the stop condition written first. **"Do not fund it" is an allowed answer.**
- **Every episode:** the decision rule must stand alone for readers who arrive from a share or search.

## Tools readers keep

- **Cost calculator:** `lab economics`, run on their own rates, volumes and staff costs.
- **Assumptions sheet:** every input, its value, its source or "invented", and the date.
- **One-page business case template.**
- **Economics card (E12).**

## Code to build

A new package, `src/lab/economics/`, with tests. No new dependencies are expected.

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

**A gap to fix first:** S5's committed logs do not record cached tokens per turn; only the local response cache does. The build exports a small usage table (counts only, no text) so that readers can reproduce E1, E3 and E4.

## Models and spend

- One paid run, E2, on `gpt-6-luna`: about 0.2 million input tokens, a few cents, in about 35 minutes (the longest gap sets the time). It still gets its estimate and budget line first.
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
