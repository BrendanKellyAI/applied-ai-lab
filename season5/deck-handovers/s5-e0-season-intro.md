# S5 E0 deck handover: Season intro

For the content agent. No experiment: the opening deck for Season 5, written once the season's
episodes were run, so the episode list, tools and links are final. It reveals no scores.

## Sources of truth

- `season5/README.md` (the season guide: titles, acts, slugs, the running case, boundaries).
- `season5/s5-build-handover.md` (the build plan as approved at Gate 1, 27 November 2026).
- `datasets/halvard-cases/README.md` and `policy.yaml` (the world, cases, photos and logs; all
  invented).
- `season4/deck-handovers/s4-e0-season-intro.md` (format and tone to match).
- `season5/agent-safety-checklist.md` and `season5/agent-card.md` (the tools; name them, show no
  results).

Branch `s5`.

## Names

| | Value |
|---|---|
| Episode code | S5 E0 |
| Title | Season 5 intro: AI agents |
| Hub slug | `season-intro` |
| Deck file | `bk-s5-e0-season-intro-v1.pdf` |
| Hub format | `season_intro` |

## The argument

Seasons 1 to 4 asked a model for an answer. Season 5 lets it act: look things up, book a visit,
issue a refund, run code on a customer's file. The question for the whole season:

**When a model can take actions, what does it take to make it useful, and what code keeps it in
bounds?**

An agent is a loop: the model asks for a tool, your code runs it, the result goes back, until
the work is done. Everything else in the season is code around that loop: tools, patterns,
memory, rules enforced in code, a sandbox, human approval, finish tests, several agents, and a
standard protocol for tools.

**One running case, invented:** a Halvard Home customer reports a faulty appliance, and the agent
resolves the case from start to finish, against a written warranty policy. Some cases come with a
receipt photo or a rating plate, some with a telemetry log the agent analyses with code, some
with a customer who pushes back, some with instructions planted in a photo or a log.

## Case recap slide

None. E0 has no reveal: do not show any score, the scoreboard or which arm wins.

## Evidence

E0 makes no measured claim. Mark every Halvard figure "invented".

| Figure | What it measures | Source | Status |
|---|---|---|---|
| 236 test and 58 dev cases | The frozen warranty cases | `datasets/halvard-cases/MANIFEST.json` | Frozen 28 November 2026 |
| 9 tools, plus a code tool | What the agent can do | `src/lab/agent/tool_specs.py` | Fixed |
| A GBP 250 approval limit | Refunds a person must approve | `datasets/halvard-cases/policy.yaml` | Invented |
| 45 telemetry logs on test | Files the agent analyses in a sandbox | `datasets/halvard-cases/telemetry/` | Invented |
| 17 episodes | The season's structure | `season5/README.md` | Plan |

## The season at a glance

| Act | Episodes | Read it when you are about to ... |
|---|---|---|
| Build an agent | E1 to E3 | decide whether a task needs an agent, and give it tools |
| Plan, see and remember | E4 to E8 | choose a pattern, read photos, give it memory, run long tasks |
| Keep it in bounds | E9 to E12 | give an agent write access, code to run, money to spend |
| Scale and choose | E13 to E15 | split work between agents, share tools, pick a framework |
| Recap | E16 | need the whole season on one page |

Titles for every episode are in `season5/README.md`; use them as written.

## Teach before results

**Terms to define:** agent, tool, tool call, the loop, trajectory, harness, reference agent.

**The reference agent:** one agent, settings fixed in `season5/reference.yaml`; an episode's arm
replaces it only if its interval of cases resolved sits clear above the reference's with no rise
in unsafe actions. Say the bar; do not say whether anything cleared it.

## Slide ideas

1. **From answering to acting.** Seasons 1 to 4 in one line each; this season the model acts.
2. **What an agent is:** the loop as a diagram.
3. **The running case:** one customer, one appliance, the tools, the policy.
4. **What can go wrong when a model acts:** a refund it should not issue, code it should not
   run, an instruction hidden in a photo. Call out security explicitly.
5. **How we measure:** cases resolved, unsafe actions, cost; the reference and the strict bar.
6. **The four acts,** as a map.
7. **The tools readers keep:** the agent safety checklist, the agent card, and the case
   environment (run your own agent on the dev cases, scored with no calls).
8. **Credit:** "Building AI Agents: From Design Patterns to Production" as the map of the
   ground; every claim tested on Halvard.
9. **Series map** (last slide), S5 marked.

## For leaders

**Ask your team:** "Which of our steps depend on what the model finds, and which actions would
we let it take without asking?"

## Decision rule (proposed)

None for E0; E1 opens with the first.

## Next

E1, Agents or fixed pipelines: when a task needs an agent, and when fixed code is better.

## Careful with

- **Reveal nothing:** no scores, no winners.
- **Everything at Halvard is invented,** including the policy, customers and logs.
- **Out of scope:** voice agents and coding agents (decided 27 November 2026).

## From practice

_Brendan to add one anonymised line from his own practice._
