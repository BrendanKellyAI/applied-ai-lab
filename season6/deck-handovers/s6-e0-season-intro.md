# S6 E0 deck handover: Season 6 intro

For the content agent. No experiment: the opening deck for Season 6, written once the season's episodes were done, so the list, tools and links are final. It reveals no results.

## Sources of truth

- `season6/README.md` (the season guide: titles, acts, slugs, running case, boundaries).
- `season6/case/assumptions.yaml` (Halvard's invented business inputs and the funding rule).
- `season5/deck-handovers/s5-e0-season-intro.md` (format and tone to match).
- `season6/economics-card.md` and `season6/business-case-template.md` (the tools; name them, show no results).

Branch `s6`.

## Names

| | Value |
|---|---|
| Episode code | S6 E0 |
| Title | Season 6 intro: AI economics |
| Hub slug | `season-intro` |
| Deck file | `bk-s6-e0-season-intro-v1.pdf` |
| Hub format | `season_intro` |

## The argument

Season 3 chose what Halvard Home should build. Seasons 4 and 5 built it and measured how well it
works. All of them left one thing out: the money. The question for the whole season:

**What does AI really cost, and how can you tell whether it pays?**

Most talk about AI cost is about the price of tokens. That is one line of the bill. The season
adds the others, one at a time: people's time, mistakes, upkeep, changing models. It ends with a
decision for each system, under a rule fixed before any figure was worked out.

**One running case, invented:** Halvard's finance director asks what three systems cost and whether
they pay: message triage, reply drafts from the library, and the warranty case agent.

## Case recap slide

None. E0 has no reveal: do not show a cost, a payback time or which systems are funded.

## The figures E0 may show

E0 makes no measured claim. Mark every Halvard figure "invented".

| Figure | What it is | Source |
|---|---|---|
| 20,250 messages a month | Written contacts for triage | `assumptions.yaml`, `triage.volume` |
| 9,000 contacts a month | Reply drafts | `assumptions.yaml`, `drafts.volume` |
| 3,200 claims a month | Warranty | `assumptions.yaml`, `warranty.volume` |
| 18 months, above zero, 80% | The funding rule: payback, net present value, checks that stay positive | `assumptions.yaml`, `funding_rule` |
| 13 episodes | The season's structure | `season6/README.md` |

## The season at a glance

| Act | Episodes | Read it when ... |
|---|---|---|
| Read the bill | E1 to E2 | the first invoice arrives |
| Price the outcome | E3 to E6 | someone quotes a cost per token |
| Lower the cost | E7 to E9 | someone proposes a router, your own GPU or a new provider |
| Make the case | E10 to E11 | you are comparing vendors or asking for budget |
| Recap | E12 | you need the whole season on one page |

Titles for every episode are in `season6/README.md`; use them as written.

## Teach before results

**Terms to define:** token, unit cost, total cost of ownership, break-even, payback, net present
value. One plain line each.

**Two kinds of episode:** a *calculation* is arithmetic over usage the course already recorded; an
*experiment* makes new model calls with a pre-registration. E2 is the only experiment.

## Slide ideas

1. **"What does it cost, and does it pay?"** The finance director's question.
2. **Where we are:** Seasons 3, 4 and 5 in one line each; all left the money to this one.
3. **The bill you see:** a price per million tokens.
4. **The costs you do not see,** as empty boxes to fill: people, mistakes, upkeep, changes.
5. **The three systems,** with their monthly volumes.
6. **The rule, fixed first:** 18 months, above zero, 80% of checks.
7. **Prediction:** "Which of the three will be funded?" Do not answer; E11 does.
8. **The four acts,** as a map.
9. **The tools readers keep:** the cost calculator, the assumptions sheet, the business case template, the economics card.
10. **Series map** (last slide), Season 6 marked.

## For leaders

**Ask your team:** "Do we know what one finished piece of AI work costs us, or only what a token costs?"

## Decision rule (proposed)

None for E0; E1 opens with the first.

## Next

E1, Token pricing: what you pay for when you use an AI model.

## Careful with

- **Reveal nothing:** no costs, no payback, no winners. The prediction on slide 7 stays open.
- **Everything about Halvard's business is invented.** Say so on the case slide.
- **Out of scope:** how to engineer lower latency or inference cost (S13), hiring (S9), running a rollout (S12).

## From practice

_Brendan to add one anonymised line from his own practice._
