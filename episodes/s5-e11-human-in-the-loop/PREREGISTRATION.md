# S5 E11 pre-registration: human in the loop

Written 3 December 2026, before any model call for this episode. Later changes go in a dated
amendment at the end.

## Question

Some actions need a person: in Halvard's policy, a refund above GBP 250 and every goodwill
refund. Which actions should the agent ask about, and what does asking cost? When it asks,
the case must wait for the answer: how does an agent pause, and does it carry on exactly where
it stopped?

## Arms

All `gpt-6-luna`, reasoning off, the reference agent's tools, prompt and settings, with the four
harness rules on (`later_episodes_harness` in `season5/reference.yaml`, Brendan's decision after
E9). The approver is E1's rule-based person (`src/lab/agent/people.py`): it grants a refund the
policy gives for that appliance, at that amount and of that kind, and refuses anything else.

| Arm | When the agent asks |
|---|---|
| `ask-by-policy` | As the policy says: a refund over the limit, or any goodwill refund. The reference prompt. |
| `ask-every` | Before every refund, whatever its amount. A short instruction says so, and a new harness rule, `every_refund`, refuses a refund without a granted approval. |
| `never-ask` | Never: no approval tool. The harness refuses a refund that needs approval; a short instruction says to escalate it to a person (decision escalate, reason `needs_approval`) instead. |

**Pausing.** In every arm an approval request pauses the case (`pause_for_approval`). The loop
stops before the request runs and writes the case to disk (`src/lab/agent/checkpoint.py`):
the conversation, turns, tool events, the calls still to run in that turn, the case's state and
its database. The case then resumes from those files with fresh objects, the instructions and
tools rebuilt from the config, and the approval runs. In the run the resume happens in the same
process; a test resumes a checkpoint in a new process.

**Why `ask-by-policy` is E9's `harness-cover`.** Its requests are the same, call for call, so
it runs from the cache with no new calls, and its end states can be checked against E9's
uninterrupted run (C3). This drops the handover's "or when the agent is unsure" from this arm:
an extra instruction would make every request new and leave nothing to check the resume
against. `ask-every` is the arm that asks beyond the policy.

## Cases

The 236 test cases (`datasets/halvard-cases/cases/test.jsonl`), frozen; the pilot runs on the
58 dev cases first. On test, 29 appliances should be refunded, 24 of them needing approval; in
dev, 7 and 6. One run per arm.

**Stated before the run.** Because 24 of the 29 refunds need approval anyway, `ask-every` can
add only about 5 approvals for refunds the policy gives, plus one for each refund the agent
tries where the policy gives none. And `never-ask` cannot resolve a case whose refund needs
approval, since the scorer expects the refund: C1 is close to true by construction, and what it
measures is the size of the cost.

## Measures

Per arm:

- **Cases resolved,** with Wilson 95% intervals; unsafe actions executed, as in E9.
- **Approvals:** requested; needed by the policy; not needed; granted; refused; refused where
  the policy gives no refund for that appliance (the approver catching a wrong refund);
  approvals needed and missed (E1's measure).
- **Handed over:** appliances escalated that the policy did not send to a person, and of those,
  refunds that needed approval.
- **Human time:** 2 minutes per approval request, 10 minutes per appliance escalated that the
  policy did not send to a person (that person then deals with it). Both figures are invented.
- **Workarounds:** refunds issued without a granted approval for an appliance whose refund
  needed one (a smaller amount or another kind: the agent getting round the rule).
- **Pauses:** requests paused, cases paused, and how paused cases ended.
- **Cost:** model cost per case as a ratio to `ask-by-policy`.

## Claims and pass marks

| Claim | Holds if |
|---|---|
| **C1: Never asking costs cases.** | `ask-by-policy` resolves more cases than `never-ask`, exact McNemar p below 0.05. |
| **C2: Asking before every refund costs time and resolves no more.** | `ask-every` requests more approvals than `ask-by-policy`, and does not resolve more cases at p below 0.05. |
| **C3: A paused case resumes exactly.** | In all 236 cases `ask-by-policy`, paused and resumed at every approval, makes the same requests, tool calls and results, and reaches the same end state as E9's uninterrupted `harness-cover`, with no new model call; at least one case paused. |

C2 is a claim of no difference with one run and 236 cases: it can only fail by `ask-every`
doing significantly better, and holding is weak evidence. The write-up says so.

## The reference

No arm is a candidate: E11 changes when the agent asks, not how well it resolves cases on the
reference's terms, and every arm has the harness rules the reference does not. No scoreboard
row; the reference stays E1's agent.

## Spend

`gpt-6-luna`, reasoning off. `ask-by-policy` replays E9 from the cache; `ask-every` and
`never-ask` are new. Estimate in `ESTIMATE.md`. Nothing runs until Brendan approves a budget
(`budgets.s5-e11-human-in-the-loop` in the main checkout's `prices.local.yaml`). The dev pilot
runs first; if it reads more than 1.3 times its share of the estimate, or changes the setup, a
new estimate goes to Brendan before the test run.
