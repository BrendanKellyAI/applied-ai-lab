# AI economics: the card

A tool from Season 6 (E12). Every decision rule the season produced, with its evidence and the
question to ask your team. Halvard Home and its business inputs are invented; token use and
quality are measured. It is one worked case, not a rule for your firm.

**Status: 29 December 2026.** E1 to E11 are in. Prices are list prices of that date.

## The season in one line

The model bill is the easiest cost to see and was the smallest one that mattered: judge AI by the
cost of a finished, correct piece of work.

## The rules

| Ep | Rule (proposed) | Evidence | Ask your team |
|---|---|---|---|
| E1 | Ask for the bill split into input, cached input and output before trying to reduce it. The largest count is often not the largest cost. | Cached input was 81% of the warranty agent's tokens and 21% of its cost | Which line of our AI bill is the largest, and who has looked? |
| E2 | Put the text that never changes first, get it past the provider's minimum length, and check how far apart your calls are. Under 30 minutes, count on the saving. Over it, do not put it in the budget. | 40 of 40 repeats cheap at 25 minutes, 0 of 40 at 35 | How far apart are our calls, and does our saving survive a quiet hour? |
| E3 | Divide the whole cost by the pieces of work finished correctly. A cost per call or per token cannot tell you whether a system is worth running. | Pipeline GBP 4.69 a case but 7.38 a resolved case; agent with rules in code 5.36 and 5.80 | What does one finished, correct task cost us, people included? |
| E4 | Estimate what one mistake costs before comparing systems. Then find the cost at which the answer changes, and ask which side of it you are on. | The pipeline becomes cheaper than the agent above about GBP 49 a mistake | What does one wrong answer cost us, and who pays it? |
| E5 | Budget from a pilot on your own work, give a range, and set a spending cap at the provider. Without a pilot, plan for up to twice the estimate. | Own pilot: 0.95 to 1.13 times the estimate. Without one: 0.40 to 1.74 | Was this budget built from a pilot, or from a guess? |
| E6 | Before approving a build, ask who will look after it and for how many days a month. That line usually outgrows the build. | Upkeep was the largest line for all three systems; model calls under 0.3% | Who looks after this in year two? |
| E7 | Work out the most a router could gain before building one. If the best possible gain is small, spend the time elsewhere. | A perfect router gained 12 to 14 answers in 520 | What is the best this could possibly do for us? |
| E8 | Compare an always-on machine with your real monthly API bill. If the bill is less than the rent, host your own only for another reason: data that may not leave, no connection, or hardware you already own. | Break-even at about 183 times Halvard's volume | Are we hosting this to save money, or for a reason we can name? |
| E9 | Keep a test set ready so a forced switch takes days. Move for quality, risk or retirement; for price, only when the yearly saving is larger than the work. | One switch GBP 2,400; the bill GBP 6.25 a month | If our model were retired next month, how would we know the new one works? |
| E10 | Choose the pricing that puts each risk on whoever can control it, and compare every quote with your own cost per finished task. | Own cost per finished task: GBP 0.06, 0.43 and 2.03 | Under this contract, who pays when the answer is wrong? |
| E11 | Fix the rule before the numbers, show the one assumption that would change the answer, and treat "not yet" as a result. | Triage and drafts funded; the warranty agent not yet; the simpler pipeline passes | What result would make us stop? |

## The decision for Halvard

| System | Payback | Net present value, three years (GBP) | Decision |
|---|---|---|---|
| Message triage | 2.6 months | 101,927 | Fund |
| Reply drafts | 7.8 months | 74,429 | Fund |
| Warranty agent, rules in code | 85 months | -33,738 | Not yet |
| Warranty pipeline, same claims | 13.7 months | 71,951 | Passes the rule, narrowly |

The pipeline was compared after the agent failed. 9 wrong cases against 15, of 236, is a small
difference: measure both on more cases first.

## Five questions before you approve an AI budget

1. What does one finished, correct task cost today, and with the system?
2. What does one mistake cost, and how often does each make one?
3. Will the time saved be put to use, and by whom?
4. Who looks after it, for how many days a month?
5. What result would make us stop?

## Run your own

- [Assumptions sheet](case/assumptions.yaml): copy it, change the values, then
  `uv run lab economics case --assumptions my-assumptions.yaml`.
- `uv run lab economics cost --help`: one task's model bill, from your own token counts.
- [One-page business case template](business-case-template.md).
