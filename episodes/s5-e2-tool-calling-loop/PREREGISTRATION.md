# S5 E2 pre-registration: tool calling from scratch

Written 28 November 2026. E2 makes no new model calls: it reads E1's and E3's runs.

## Question

What is an agent, in code? E2 shows that the E1 agent is one short loop: the model asks for a
tool, your code runs it, the result goes back, repeat.

## What E2 shows

- **The loop:** `src/lab/agent/minimal_loop.py`, one function (`run_agent`) of about 15 lines,
  kept beside the full harness (`src/lab/agent/loop.py`).
- **It is the same loop:** on the same case, the minimal loop sends exactly the requests the full
  loop sends (`tests/agent/test_minimal_loop.py`, on the mock provider). So E1's case T-001
  steps through the minimal loop entirely from E1's cached replies, with no new call
  (`demo.py`, writing `results/minimal-T-001.md`).
- **One case stepped through:** each request, the tool the model asked for, the code that ran it,
  the result, and the next turn.

## Reported, without a pass mark

From E1's agent on the 236 test cases: tool calls per case, turns per case, how often the model
asked for a tool that does not exist, and how often its arguments could not be read. From E3's
arms on the same cases, once they have run: the same counts under terse tool names and strict
schemas, to show what a poorly described tool does to the loop.

## Spend

None. `demo.py` refuses to make a call: a request the cache does not hold stops it. Without the
cache, it uses the mock oracle.
