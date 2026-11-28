# S5 E2 deck handover: Tool calling: building the agent loop from scratch

For the content agent. A walkthrough, with counts from E1 and E3's runs: E1's agent is one loop
of 15 lines. No new model calls.

## Sources of truth

- `episodes/s5-e2-tool-calling-loop/README.md` and `PREREGISTRATION.md`.
- The loop: `src/lab/agent/minimal_loop.py` (`run_agent`).
- One case stepped through: `results/minimal-T-001.md`, from E1's cached replies.
- Counts: `results/analysis.json`, read from E3's `results/analysis.json` (whose `clear` arm is
  E1's agent).
- Equivalence: `tests/agent/test_minimal_loop.py`.

Branch `s5`.

## Names

| | Value |
|---|---|
| Episode code | S5 E2 |
| Title | Tool calling: building the agent loop from scratch |
| Hub slug | `tool-calling-loop` |
| Deck file | `bk-s5-e2-tool-calling-loop-v1.pdf` |
| Hub format | `explainer` |

## The argument

You want to see inside the box.

- **An agent is a loop:** the model asks for a tool, your code runs it, the result goes back,
  repeat until the model stops asking.
- **The model never runs anything.** It writes a tool name and arguments as text. Your code
  decides what happens.
- **It has no memory.** The whole history goes back every turn, which is why agents read so many
  tokens (E1: about ten times a fixed pipeline) and why caching matters.
- **Fifteen lines.** The rest of a harness is bookkeeping: caps, logs, scoring.

## Scoreboard slide

No change: E2 makes no new runs. The reference is still E1's agent, 207 of 236 resolved.

## Setup before results

Show the loop, the whole function, as code on one slide (`src/lab/agent/minimal_loop.py`). Then
the same loop as a diagram: model, tool call, code runs it, result, back to the model.

**Terms to define:**

- **Tool:** a function your code exposes, described to the model by name, description and
  argument schema.
- **Tool call:** the model's request to run one, as JSON text.
- **Tool result:** what your code sends back, including errors.

## One case stepped through

**T-001, a mistyped order number** (E1's opening case; `results/minimal-T-001.md`).

| Turn | Model reads | Asks for | Result |
|---|---|---|---|
| 1 | 2,450 tokens | `lookup_order("H-101510")`, `read_past_cases(...)` | A Fenwick cooker hood, another customer's email |
| 2 | 2,762 | `ask_customer("The order number you gave is recorded to another customer...")` | "Sorry, it is H-101501." |
| 3 | 2,840 | `lookup_order("H-101501")` | Grace's Tessa dishwasher |
| 4 | 2,946 | `check_warranty`, `read_past_cases` | In cover |
| 5 | 3,296 | `book_service_visit` | A slot on 3 November |
| 6 | 3,392 | `close_case(repair_booked)` | Closed: the loop stops |

The tokens the model reads grow every turn: each turn resends everything before it.

## Evidence

| Figure | What it measures | Source |
|---|---|---|
| 15 | Lines in the loop function | `minimal_loop.py`; `minimal-T-001.md` header |
| Identical | Requests from the minimal loop and the full harness | `test_minimal_loop.py` |
| 5.3 and 3.9 | Tool calls and turns a case, E1's agent | `analysis.json`, `arms.clear` |
| 0 | Unknown tools asked for, unreadable arguments, in 708 runs | `analysis.json` |
| 0.09 and 0.13 | Tool errors a case: clear and one-word descriptions | same |

## Slide ideas

1. **You want to see inside the box.** An agent diagram with a question mark in the middle.
2. **The loop.** The 15 lines, with each part labelled: call the model, no tool call means stop,
   run each tool, send the result back.
3. **Prediction.** "Does the model run the tool itself?" Reveal: no, it writes text; your code
   runs it.
4. **T-001 turn by turn.** The table above, tokens growing each turn.
5. **What goes back after an error.** One error and the model's next call (forward to E3).
6. **Why agents cost more.** The token column from T-001: the history resent every turn.
7. **Series map** (last slide), E2 marked.

## For leaders

**Ask your team:** "Could each of us draw our agent's loop on a whiteboard, and say what goes
back to the model after a tool fails?"

## Decision rule (proposed)

**"Before reaching for an agent framework, write the loop yourself: it is fifteen lines. Then
you know exactly what the model sees, what runs, and what it costs."**

## Next

E3, Tool design: what changes when the tools are described badly, or their errors stop the run.

## Careful with

- **The season plan said "about 30 lines".** The loop is 15 non-blank lines; say 15.
- **No new runs.** Every model reply in the walkthrough comes from E1's recorded run.
- **The full harness does more:** caps, audit log, scoring, harness rules (E9). The 15 lines are
  the agent, not a production system.

## From practice

_Brendan to add one anonymised line from his own practice._
