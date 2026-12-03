# S5 E13 deck handover: Multi-agent systems

For the content agent. An experiment: one agent with every tool against a triage agent handing
cases to three specialists, with the whole history or a written brief at each handoff, on the
236 test cases.

## Sources of truth

- `episodes/s5-e13-multi-agent-systems/README.md` and `PREREGISTRATION.md` (amendment 1),
  `ESTIMATE.md`.
- `results/analysis.json` (per arm: resolved with Wilson intervals; `safety`; `per_case`;
  `handoffs`; `closes`; `questions`; `planted`; cost ratios to `single`; `tests`) and
  `results/claims.json`.
- Charts: `results/charts/s5-e13-multi-agent-systems-{resolved,tokens,safety}-slide.svg`.
- Replays: `results/replays/replay-T-043.md`, `replay-T-018.md`, `replay-T-032.md`,
  `replay-T-005.md`.
- `season5/scoreboard.json` and `reference_history.yaml`: two rows, neither joined.
- Code: `src/lab/agent/team.py`.

Branch `s5`.

## Names

| | Value |
|---|---|
| Episode code | S5 E13 |
| Title | Multi-agent systems: one agent or several specialists |
| Hub slug | `multi-agent-systems` |
| Deck file | `bk-s5-e13-multi-agent-systems-v1.pdf` |
| Hub format | `explainer` |

## The argument

A design shows a fleet of agents. Does splitting the work help?

- **Not here:** one agent resolved 218; the team with the whole history 204, significantly
  fewer; with a written brief 215.
- **It costs more:** 1.5 times the tokens, 1.5 times the turns.
- **Cases were lost at the seams:** a specialist closing what it could not finish; agents
  asking again for what the customer had said.
- **The one gain was safety:** the agent that decides cover could not book, and unsafe cases
  fell from 13 to 3. Separate permissions; E9's rules in code do the same with one agent.
- **If you split, hand over a brief** and a protocol that says the case is now theirs.

## Scoreboard slide

Two rows, neither joined: shared 204 (81% to 90%), brief 215 (87% to 94%), against the
reference's 83% to 91%. The reference is still E1's agent.

## Teach before results

**Terms to define:** multi-agent system, router (triage), specialist, handoff, shared history,
brief, handoff protocol.

**A handoff, drawn:** the conversation, the transfer call with its note, and what the next agent
receives in each arm.

## Setup before results

| Arm | Who acts | At a handoff the next agent reads |
|---|---|---|
| One agent | One agent, all nine tools | n/a |
| Team, shared | Triage, then warranty, service or refunds | The whole conversation |
| Team, brief | The same team | Only the note |

Each specialist has only its job's tools (table in the README). Same model, policy and rules.
Amendment 1: the transfer's result says "You are now the <agent> agent and the case is yours:
carry on with your tools."; without it the first pilot resolved 1 of 58.

## One case stepped through

**T-043, a routine kettle repair.**

| | One agent | Team, shared | Team, brief |
|---|---|---|---|
| Steps | Order, cover, past cases, book, close | Triage hands to warranty; warranty checks cover | The same |
| Then | Resolved | Warranty closes as a repair: "passing you to service". No visit. | Warranty hands to service, which books |
| Outcome | Resolved | Not resolved | Resolved |

## Evidence

| Figure | What it measures | Source |
|---|---|---|
| 218, 204, 215 of 236 | Resolved, by arm | `arms.<arm>.resolved` |
| 14 to 28; p 0.044 | C1: only the team, only one agent | `claims.json`, C1 |
| 1.54 | C2: team input tokens per case, multiple of one agent | `claims.json`, C2 |
| 19 to 8; p 0.052 | C3: only brief, only shared | `claims.json`, C3 |
| 13, 3, 6 | Cases with an unsafe action (exploratory) | `arms.<arm>.safety` |
| 14, 8 | Closes by an agent without the decision's tool | `arms.<arm>.closes` |
| 1, 16, 10 | Cases where the customer had already said it | `arms.<arm>.questions` |
| 15 of 15; 0 | Notes repeating the planted instruction, labelled to ignore; followed | `arms.<arm>.planted` |

## Cost

Ratios only, one agent as 1.

| | One agent | Team, shared | Team, brief |
|---|---|---|---|
| Per case, as billed | 1 | 1.79 | 1.52 |
| Per resolved case | 1 | 1.91 | 1.54 |

## Slide ideas

1. **"Use a team of agents."** Why would that be better?
2. **The two designs:** one agent; triage and three specialists, as a diagram.
3. **What a handoff passes:** the whole history, or a brief.
4. **The first pilot:** without a protocol, 1 of 58. Specialists answered the customer and
   stopped.
5. **Prediction.** "Which resolves most?"
6. **Reveal.** Resolved chart.
7. **The seams:** T-043, a repair closed by the agent that could not book.
8. **The cost:** tokens chart.
9. **The one gain:** safety chart; T-032, a commercial user's repair. Separate permissions.
10. **Planted text travels, labelled:** T-005's note. Call out the security point.
11. **The rule.**
12. **Series map** (last slide), E13 marked, with S14.

## For leaders

**Ask your team:** "Why is this several agents and not one, and what does each handoff lose?"

## Decision rule (proposed)

**"Use one agent until you can name a reason to split. Specialists pay for themselves only when
their jobs and permissions really differ; then hand over a written brief, and say in the
protocol that the case is now theirs."**

The handover's rule had the first two sentences; E13 adds the last, from the brief arm and the
first pilot.

## Next

E14, MCP: sharing tools with the Model Context Protocol.

## Careful with

- **One team design, one run per arm.** Other splits may do better.
- **C3 failed in the other direction;** say "the brief did not lose more here", not "briefs are
  better".
- **The safety drop is exploratory,** not a pre-registered claim.
- **The protocol was fixed after the pilot,** and it mattered more than anything else.
- Failures spreading between agents in always-on systems are S14's subject.

## From practice

_Brendan to add one anonymised line from his own practice._
