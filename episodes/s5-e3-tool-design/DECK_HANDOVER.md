# S5 E3 deck handover: Tool design: descriptions, schemas and error messages

For the content agent. An experiment: the reference agent with one thing changed per arm (tool
descriptions, argument schemas, or how errors come back), on Halvard Home's 236 test warranty
cases.

## Sources of truth

- `episodes/s5-e3-tool-design/README.md` and `PREREGISTRATION.md` (with Amendments 1 and 2).
- `results/analysis.json` (per arm: resolved overall and by kind with intervals, safety, tool
  errors by cause and recoveries, tokens per case, cost ratios to the reference;
  `against_reference` holds the paired tests) and `results/claims.json`.
- Charts: `results/charts/s5-e3-tool-design-{resolved,by-kind,errors,cost}-slide.svg`.
- Replays: `results/replays/{clear,raised}/replay-<arm>-T-007.md` and
  `results/replays/{clear,terse}/replay-<arm>-T-001.md`, each with `-slide.svg`.
- Per case results: `results/config/<arm>/scores.jsonl`.

Branch `s5`.

## Names

| | Value |
|---|---|
| Episode code | S5 E3 |
| Title | Tool design: descriptions, schemas and error messages |
| Hub slug | `tool-design` |
| Deck file | `bk-s5-e3-tool-design-v1.pdf` |
| Hub format | `explainer` |

## The argument

Your agent calls the wrong tool, or calls the right one wrongly. Where do you spend the effort?

- **The experiment:** E1's agent, unchanged except for one thing per arm, on the same 236 cases.
- **What mattered:** sending tool errors back. Ending the run at the first error lost 14 of the
  207 resolved cases. The agent had recovered from 19 of its 21 errors.
- **What did not:** one-word tool names with few-word descriptions resolved 204 against 207,
  and strict schemas 200. Neither difference is detectable.
- **Why:** the model never asked for a tool that does not exist or sent arguments that could not
  be read, in any arm. Nine simple tools with plain names are hard to misread.

## Scoreboard slide

No change: no arm's interval sat clear above the reference's. The reference is still E1's agent,
207 of 236 resolved (83% to 91%), 28 unsafe actions executed.

## Setup before results

| Arm | What changes |
|---|---|
| Clear (reference) | Nothing. Each description says when to use the tool, what it needs and what it returns. |
| Terse | One-word names (`orders`, `warranty`, `book`, `refund`, ...) and a few words each ("Look up orders."). |
| Strict schemas | Clear descriptions, plus argument schemas the provider enforces: every field listed, nothing extra. |
| Errors raised | Clear descriptions, but the first tool error ends the run, as an uncaught exception would. |

All `gpt-6-luna`, reasoning off; same tools, policy and cases as E1.

**Show one tool both ways**, from `src/lab/agent/tool_specs.py`: `check_warranty` with its clear
description against `warranty`, "Check warranty."

**Terms to define:** tool description, argument schema, tool error (a tool refusing its
arguments, with a hint), recovery (the same tool called again later, succeeding).

## One case stepped through

**T-007, a serial the agent did not have.** The customer's thermostat has no power.

| Step | Errors returned (clear) | Errors raised |
|---|---|---|
| 1 | Looks up the order; checks the warranty of serial "unknown": error, "check the serial on the rating plate" | The same two calls |
| 2 | Checks the warranty of the serial the order gave: in cover | The run has ended at the error |
| 3 | Books a repair, closes the case | |
| Result | Resolved | Not resolved |

Files: `results/replays/clear/replay-clear-T-007.md` and `results/replays/raised/replay-raised-T-007.md`.

## Evidence

| Figure | What it measures | Source |
|---|---|---|
| 207, 204, 200, 193 of 236 | Resolved: clear, terse, strict, raised | `analysis.json`, `arms.<arm>.resolved` |
| 83% to 91%; 76% to 86% | Wilson intervals: clear, raised | same |
| 14 and 0; Holm p 0.0004 | Cases only clear, only raised resolved (C2) | `claims.json`, C2 |
| 18 and 15; Holm p 0.73 | Cases only clear, only terse resolved (C1) | `claims.json`, C1 |
| 21, 30, 16 | Tool errors: clear, terse, strict | `arms.<arm>.tool_errors` |
| 19 of 21 | Errors the reference recovered from | same |
| 19 | Runs the raised arm ended at the first error | same |
| 0 | Unknown tools or unreadable arguments, any arm | `arms.<arm>.safety` |
| 11,641 and 9,905 | Input tokens a case: clear, terse | `per_case` |

## Cost

Ratios only, the reference's cost per case as 1.

| | Clear | Terse | Strict | Raised |
|---|---|---|---|---|
| Per case, as billed | 1 | 0.96 | 1.02 | 0.94 |
| Per resolved case | 1 | 0.98 | 1.05 | 1.01 |

Terse descriptions cut input tokens by about 15%, but caching had already made the repeated tool
list cheap, so the money saved was 4%.

## Slide ideas

1. **Your agent calls the wrong tool.** Where would you spend an afternoon: descriptions,
   schemas, or error messages?
2. **One tool, two ways.** `check_warranty` clear against terse.
3. **Prediction.** "One-word tool names: how many fewer cases out of 207?" Reveal: 3, within
   noise.
4. **Prediction.** "The tool says 'no appliance with serial unknown'. Stop, or send it back?"
5. **Reveal.** T-007 side by side.
6. **Resolved, four arms.** `resolved` chart with intervals.
7. **Errors and recoveries.** `errors` chart: 19 of 21 recovered.
8. **The rule.** Send every error back with what to try.
9. **Series map** (last slide), E3 marked.

## For leaders

**Ask your team:** "When one of our agent's tools fails, does the model see why?"

## Decision rule (proposed)

**"Send every tool error back to the model as a result it can read, with what to try instead.
Spend your effort on what comes back, not on longer descriptions."**

## Next

E4, Agent patterns: thinking as you go, planning first, or checking before acting.

## Careful with

- **C1 failed.** Do not say descriptions do not matter: with nine simple, distinct tools they did
  not matter measurably. Overlapping or many tools may differ.
- **Strict schemas had nothing to fix,** because the model sent no malformed arguments. That is
  this model and these tools.
- **Errors here carry hints.** A bare error may be harder to recover from.
- **The raised arm is exact.** Until its first error it sends the reference's requests, so its 14
  lost cases are precisely the cases the agent rescued after an error.
- **Run to run:** E1 found 13 of 60 cases change across three runs of the same agent, so a
  three case gap is noise.

## From practice

_Brendan to add one anonymised line from his own practice._
