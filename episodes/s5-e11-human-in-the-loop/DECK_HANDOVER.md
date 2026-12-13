# S5 E11 deck handover: Human in the loop

For the content agent. An experiment: the Season 5 agent asking a person for approval by policy,
before every refund, or never, on the 236 test cases, with every approval pausing the case to
disk and resuming it from there.

## Sources of truth

- `episodes/s5-e11-human-in-the-loop/README.md` and `PREREGISTRATION.md` (no amendments),
  `ESTIMATE.md`.
- `results/analysis.json` (per arm: resolved with Wilson intervals; `approvals`; `handed_over`;
  `human_minutes`; `pauses`; `workarounds`; cost ratios to `ask-by-policy`; `tests`; `resume`)
  and `results/claims.json`.
- Charts: `results/charts/s5-e11-human-in-the-loop-{resolved,asked,minutes}-slide.svg`.
- Replays: `results/replays/replay-T-021.md`, `replay-T-205.md`, `replay-T-155.md`.
- The reader's tool: `season5/agent-safety-checklist.md`, "Approval points" filled in here.
- Code: `src/lab/agent/checkpoint.py`; `run_case` and `resume_case` in `src/lab/agent/loop.py`.

Branch `s5`.

## Names

| | Value |
|---|---|
| Episode code | S5 E11 |
| Title | Human in the loop: approvals, pausing and resuming |
| Hub slug | `human-in-the-loop` |
| Deck file | `bk-s5-e11-human-in-the-loop-v1.pdf` |
| Hub format | `explainer` |

## The argument

"Keep a human in the loop" is easy to say. Which actions, and what happens while the human
thinks?

- **Ask where the policy says a person decides.** That resolved 218 of 236.
- **Taking the person away does not take the work away:** never asking resolved 199, and sent
  21 appliances to a person as escalations: three times the human time.
- **Without an approver, the agent works round the rule:** three refunds became a repair or a
  decline, decisions that need no one.
- **Asking every time added a check, not cases:** 221 against 218, not significant; but the
  approver refused 5 refunds the policy does not give.
- **A pause is a save and a load.** 47 cases paused and resumed from disk; checked against an
  uninterrupted run, 236 of 236 matched.

## Scoreboard slide

Not a candidate: E11 changes when the agent asks, and every arm has the harness rules the
reference does not. No scoreboard row; the reference is still E1's agent.

## Teach before results

**Autonomy levels:** use S3 E5's levels without re-presenting them; this episode builds the
"acts, with approval for named actions" level.

**What a pause needs:**

| Saved | Rebuilt | Never saved |
|---|---|---|
| The conversation, tool calls and results, the calls still to run, the case's state and database | Instructions and tools, from the config | The model client, open connections, anything only in memory |

**Terms to define:** approval point, checkpoint, resume, idempotent, escalation.

## Setup before results

| Arm | When the agent asks |
|---|---|
| By policy | A refund over GBP 250, or any goodwill refund (the reference prompt) |
| Every refund | Before every refund; code refuses a refund without approval |
| Never | No approval tool; escalate a refund that needs approval |

`gpt-6-luna`, reasoning off, the four harness rules on in every arm. The approver is rule based:
it grants exactly the refund the policy gives. 29 refunds due on test, 24 needing approval.

## One case stepped through

**T-021, a tumble dryer 37 days out of cover: a GBP 107.50 goodwill refund, which needs
approval.**

| | By policy | Never |
|---|---|---|
| Checks | Order, past cases, warranty: out of cover | The same |
| Then | **Pauses**, written to disk; approver grants; resumes | No one to ask |
| Action | Refund with the approval id | Escalates: "needs approval" |
| Outcome | Resolved | A person finishes it |

## Evidence

| Figure | What it measures | Source |
|---|---|---|
| 218, 221, 199 of 236 | Resolved: by policy, every refund, never | `arms.<arm>.resolved` |
| 27 to 8; p 0.002 | C1: cases only by policy, only never | `claims.json`, C1 |
| 13 to 10; p 0.68 | C2: cases only every refund, only by policy | `claims.json`, C2 |
| 20, 27, 0 | Approval requests | `arms.<arm>.approvals.requested` |
| 2, 5 | Refused: refunds the policy does not give | `arms.<arm>.approvals.refused_no_refund_due` |
| 3, 2, 21 | Escalations the policy did not call for | `arms.<arm>.handed_over` |
| 70, 74, 210 | Human minutes (invented 2 and 10) | `arms.<arm>.human_minutes` |
| 16 of 24 | Approval refunds escalated, never asking | `arms.never-ask.handed_over` |
| 236 of 236; 0 new calls | C3: resumed cases the same as E9's | `resume` |
| 13, 10, 10 | Cases with an unsafe action | `arms.<arm>.safety` |

## Cost

Ratios only, asking by policy as 1.

| | By policy | Every refund | Never |
|---|---|---|---|
| Per case, as billed | 1 | 0.96 | 0.94 |

## Slide ideas

1. **"Keep a human in the loop."** Which actions, and what happens while they think?
2. **Prediction.** "Ask by policy, every time, or never: which resolves most?"
3. **Reveal.** `resolved` chart.
4. **Where the work went.** `asked` chart: approvals or escalations.
5. **Human time.** `minutes` chart: never asking costs three times.
6. **Working round the rule.** T-155: no one to ask, so it declined.
7. **The approver as a check.** T-205: a goodwill refund after pushback, refused.
8. **A pause is a save and a load,** the table above; T-021 stepped through.
9. **How we know it is exact:** 236 of 236, no new calls.
10. **The checklist** line, and the rule.
11. **Series map** (last slide), E11 marked, with S3 E5 and S15.

## For leaders

**Ask your team:** "When our agent stops for a human, where does it wait, and could it pick up
tomorrow on another machine?"

## Decision rule (proposed)

**"Ask a human before actions that cost money or cannot be undone, and only then. Every extra
approval is time someone spends; every approval removed comes back as an escalation."**

The handover's rule had the first two sentences; E11 adds the last, from the never-ask arm.

## Next

E12, Self-checking loops: stop conditions, retries and budget caps.

## Careful with

- **C1 is close to true by construction:** the scorer expects the refund. Present the size.
- **C2 is a claim of no difference** from one run; do not say "proved no better".
- **Prompt changes move cases both ways:** 23 cases changed between by policy and every refund;
  most are the model taking another path.
- **The minutes are invented;** the ratio is the point.
- **The approver is a rule,** instant and always right.
- **The in-run resume was in one process,** from the files; the new-process resume is a test.

## From practice

_Brendan to add one anonymised line from his own practice._
