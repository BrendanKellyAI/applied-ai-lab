# S5 E15 deck handover: Agent frameworks

For the content agent. No experiment: a decision framework from the season's results, set
against what the main agent frameworks and two managed platforms document.

## Sources of truth

- `episodes/s5-e15-agent-frameworks/README.md`: the parts table, the comparison, the snippets
  (none run here) and the decision table.
- The season's evidence it cites: E2, E3, E7 to E13 READMEs and `results/analysis.json` in each.
- Framework documentation as read on 3 December 2026 (URLs in the README). **Check product
  names, features and snippets again close to publication.**

Branch `s5`.

## Names

| | Value |
|---|---|
| Episode code | S5 E15 |
| Title | Agent frameworks: build the loop or adopt one |
| Hub slug | `agent-frameworks` |
| Deck file | `bk-s5-e15-agent-frameworks-v1.pdf` |
| Hub format | `decision_framework` |

## The argument

Every agent framework sells the loop. The loop is 15 lines.

- **What a framework saves:** the plumbing around the loop: pausing and resuming, sessions,
  tracing, handoffs, hosting.
- **What it does not:** the rules your business depends on (E9), the limits of the sandbox
  (E10), and the test that says the agent is finished (E12). Those moved this season's results,
  and they are yours to write in every option.
- **A managed platform** also runs the sandbox and stores the state, at the price of control
  and of where your data lives.

## Scoreboard slide

None: no calls. One line: the reference is still E1's agent; see E16.

## Teach before results

**Terms to define:** framework, SDK, managed platform, runtime, session, checkpointer, guardrail,
tracing.

## Setup before results

The parts table in the README: each part this repo built, its episode, its size in lines, and
what it changed on Halvard's cases. Present it as the bill of materials for an agent.

## One case stepped through

The same one-tool agent in each framework (README snippets), beside the 15-line loop. Say on
the slide that the framework snippets were not run here and are dated.

## Evidence

| Figure | What it measures | Source |
|---|---|---|
| 15 lines | The whole loop, sending the same requests as the full harness | E2 README |
| 24 to 13 | Cases with an unsafe action, rules in code | E9 README |
| 28 of 28 | Escape attempts stopped by the sandbox | E10 README |
| 236 of 236 | Resumed cases matching an uninterrupted run | E11 README |
| 35 to 45 of 45 | Correct diagnoses with a finish test | E12 README |
| 602 lines | The loop with every episode's options | `src/lab/agent/loop.py` |

## Cost

No calls. Hosting and tracing costs of the platforms are S6's subject.

## Slide ideas

1. **"Which framework should we use?"** First: what would it do for you?
2. **The loop is 15 lines.** The E2 loop on one slide.
3. **The bill of materials:** the parts table as a diagram around the loop.
4. **Prediction.** "Which parts would a framework give you?"
5. **Reveal.** The comparison table, with the three rows no option writes for you highlighted.
6. **The same agent, four ways:** snippets side by side, dated, "not run here".
7. **Managed platforms:** what they host, and the data question.
8. **The decision table.**
9. **Keep three things you can inspect:** requests, tool calls, replay.
10. **Series map** (last slide), E15 marked, with S6 and S12.

## For leaders

**Ask your team:** "Which parts of our agent did we write, which did the framework give us, and
could we replay yesterday's worst case?"

## Decision rule (proposed)

**"Build the loop yourself until you know what you need; adopt a framework for the parts you
would otherwise rebuild. The rules, the sandbox's limits and the finish test stay yours."**

## Next

E16, Season 5 recap: where the agent started, where it ended, and the rules that came out.

## Careful with

- **No framework was run.** The comparison is documentation, read on one date.
- **"Not checked" cells** mean the pages read did not cover the feature, not that it is absent.
- **Line counts** are this repo's experimental code.
- Costs of frameworks and platforms belong to S6; rollout to S12.

## From practice

_Brendan to add one anonymised line from his own practice._
