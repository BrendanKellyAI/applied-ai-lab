# S5 E16 deck handover: Season 5 recap

For the content agent. No experiment: the season's decision rules and numbers on one page, from
the committed results.

## Sources of truth

- `season5/agent-card.md`: every rule, its evidence and its "Ask your team" question, and the
  final scoreboard. **The reader's page for this episode.**
- `season5/charts/recap.json` and `season5/charts/s5-recap-ladder-{slide.svg,slide.png,article.png}`
  (`uv run python season5/recap.py`): every arm on the 236 test cases with its Wilson interval,
  what joined the reference, and the claim tally.
- `season5/scoreboard.json` and `season5/reference_history.yaml`.
- `season5/agent-safety-checklist.md` and `season5/case-environment.md`: the two tools readers
  keep.
- Each episode's `DECK_HANDOVER.md` (E1 to E14) and `season5/deck-handovers/` (E0, E15).

Branch `s5`.

## Names

| | Value |
|---|---|
| Episode code | S5 E16 |
| Title | Season 5 recap: decision rules for building agents |
| Hub slug | `recap` |
| Deck file | `bk-s5-e16-recap-v1.pdf` |
| Hub format | `recap` |

## The argument

An agent is a 15-line loop. What made it useful and safe on Halvard's warranty cases was the
code around it:

- **Rules in code,** not in the prompt (E9): unsafe cases from 24 to 13.
- **A sandbox** for the code it writes (E10): 28 escapes stopped in 28.
- **A finish test** that code can run (E12): correct diagnoses from 35 to 45 of 45.
- **Approvals where the policy puts them,** and only there (E11).

Most of what looked like it should help did not: planning first, a check pass, terse or strict
tool definitions, compaction, a team of specialists. One agent, well fenced, did best.

## Scoreboard slide

The reference is still E1's agent: 207 of 236 resolved (83% to 91%), unsafe actions in 24
cases. Nothing cleared the strict bar (an interval clear above the reference's, no rise in
unsafe actions). The best arm was E9's rules in code with the cover check, 218 (88% to 95%),
unsafe actions in 13 cases; every episode from E10 ran with those rules on. The ladder chart
shows every arm on the 236 test cases.

## The season in numbers

| Figure | What it measures | Source |
|---|---|---|
| 207, 150 of 236 | E1: agent, fixed pipeline | E1 `analysis.json` |
| 218 of 236 | The best arm, E9's rules in code with the cover check | `scoreboard.json` |
| 24 to 13 | Cases with an unsafe action, reference to the best arm | E9 `analysis.json` |
| 1 of 11 rows | Rows on the test cases that joined the reference (E1's agent itself) | `recap.json`, `joined` |
| 18 held, 14 failed | Pre-registered claims on test data, E1 to E14 | `recap.json`, `claims_total` |
| 28 of 28 | Escape attempts the sandbox stopped | E10 `analysis.json` |
| 35 to 45 of 45 | Correct diagnoses with a finish test | E12 `analysis.json` |
| 218, 204, 215 | One agent, a team with shared history, with a brief | E13 `analysis.json` |
| 928 of 928 | Requests identical through MCP | E14 `analysis.json` |

## The flips a total hides

- **E13:** the team with shared history resolved 14 fewer than one agent; 42 cases changed
  hands, 14 one way and 28 the other.
- **E12:** cases resolved did not move (35), while correct diagnoses rose by 10: the test came
  after the repair was booked.
- **E11:** never asking for approval resolved 199 and sent 21 appliances to a person as
  escalations: the human work did not go away, it moved.
- **E9:** the cover check added 4 resolved cases and lost none, yet missed its pass mark
  (p 0.125); a total of +4 is not evidence on 236 cases.

## Every rule

Copy the rules from `season5/agent-card.md` as they stand: one per episode, E1 to E15, each
with its evidence line and question. E16 adds none.

## Slide ideas

1. **"What did a season of agents teach us?"** The question, and Halvard in one line.
2. **The loop:** 15 lines, drawn; then the parts around it, drawn as a ring (rules, sandbox,
   finish test, approvals, memory, context, tools).
3. **The ladder:** the chart; the reference marked; nothing cleared the bar.
4. **What helped,** one slide each with one number: rules in code, the sandbox, the finish test.
5. **What did not,** on one slide: planning, a check pass, compaction, a team. Say why each
   failed, in one line.
6. **The flips a total hides:** E13's 14 and 28, as two arrows.
7. **Prediction:** "How many of 32 claims held?" Reveal: 18.
8. **The rules,** grouped by act: decide, build, make it safe, scale and choose.
9. **The card:** a picture of `agent-card.md`, to download.
10. **Run your own:** the case environment, one slide.
11. **What S5 left for later** (table below).
12. **Series map** (last slide).

## For leaders

**Ask your team:** "Which of our agent's rules live only in its prompt?" (E9's, the season's
single most useful question.)

## Decision rule (proposed)

The season's in one: **"Use an agent only where the next step depends on what it finds; then
put every rule that must never break in code around it, and test that it has finished."**

## What S5 leaves to later seasons

| S5 | Leaves to |
|---|---|
| E15 | S6: the cost of frameworks and platforms; S12: rollout |
| E6 | S7: parsing documents at scale |
| All | S8: building your own evaluations (S5 used fixed ones) |
| E6, E7, E9, E10, E14 | S11: prompt injection, memory poisoning, red-teaming |
| E12, E13 | S14: always-on agents, watchdogs, recovery |
| E11 | S15: approval policy and controls |

## Next

Season 6.

## Careful with

- **One invented company, one cheap model, reasoning off,** one run per arm on the test cases.
  Every rule is evidence from Halvard's cases, not a law.
- **"Nothing joined the reference"** is about the strict bar, not about nothing helping: E9's
  rules cut unsafe cases by almost half.
- **Several results were exploratory,** not pre-registered (E13's safety drop); say so.
- **No claim-verdict slides;** the tally is one number on one slide.

## From practice

_Brendan to add one anonymised line from his own practice._
