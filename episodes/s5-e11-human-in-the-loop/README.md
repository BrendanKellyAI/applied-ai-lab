# S5 E11: Human in the loop

Halvard's policy says a person approves a refund above GBP 250 and every goodwill refund. E11
asked which actions the agent should ask about, what asking costs, and how a case waits for the
answer. Three arms on the 236 test cases: ask by policy, ask before every refund, never ask.
In every arm an approval request paused the case, wrote it to disk and resumed it from the
files. Claims and pass marks are in [`PREREGISTRATION.md`](PREREGISTRATION.md), unchanged after
the dev pilot.

**Result: ask by the policy. Never asking lost cases and tripled the human time, because the
work went to a person anyway, as escalations. Asking before every refund resolved no more
cases. Every paused case resumed exactly where it stopped.**

- **Never asking costs cases (C1 held):** 199 resolved against 218; 27 cases only by asking,
  8 only by never asking (exact McNemar p 0.002).
- **Asking every time resolves no more (C2 held):** 221 against 218 (p 0.68), with 27 approval
  requests against 20. Its extra approvals did catch 5 goodwill refunds the policy does not
  give.
- **Pausing is exact (C3 held):** in all 236 cases, asking by policy with every approval paused
  and resumed made the same requests and tool calls, and reached the same end state, as E9's
  uninterrupted run, with no new model call. All 47 paused cases, across the arms, finished.
- **Human time:** 70 minutes by policy, 74 asking every time, 210 never asking (invented: 2
  minutes an approval, 10 an escalation).

## Pausing and resuming

An approval is not instant: a person answers when they can. So the case stops.

1. The agent calls `request_approval`. Before it runs, the loop raises a pause.
2. The case is written to a folder (`src/lab/agent/checkpoint.py`): the conversation, the
   turns, the tool calls and results so far, the calls still to run in that turn, the case's
   state, and its database, serialised.
3. The approver decides. The case is read back with fresh objects: the instructions and tools
   are rebuilt from the config, everything else comes from the files. The approval runs, and
   the loop carries on.

What is not saved matters as much: no model client, no open connection, nothing that only
lives in memory. A test resumes a checkpoint in a new Python process and gets the same end state
as a run that never paused. In the run, the resume was in the same process, from the files.

**Why the check is strong.** `ask-by-policy` has E9's `harness-cover` settings exactly, so if
the resumed conversation differed by one character, its next request would miss the cache and
go to the model. None did: 236 of 236 cases matched E9, call for call.

## The design

| Arm | When the agent asks |
|---|---|
| `ask-by-policy` | A refund over GBP 250, or any goodwill refund. The reference prompt. |
| `ask-every` | Before every refund. An instruction says so; a harness rule refuses a refund without a granted approval. |
| `never-ask` | Never: no approval tool. The harness refuses a refund that needs approval; the instruction says to escalate it to a person. |

- **The same in every arm:** `gpt-6-luna`, reasoning off, the four harness rules on, the
  reference tools and prompt. The approver is rule based: it grants the refund the policy
  gives, at that amount and kind, and refuses anything else.
- **Cases:** the 236 test cases, after a pilot on the 58 dev cases. 29 appliances should be
  refunded, 24 of them needing approval, so asking before every refund could only ever add a
  few approvals.

## Results

| Of 236 test cases | `ask-by-policy` | `ask-every` | `never-ask` |
|---|---|---|---|
| Resolved (Wilson 95%) | 218 (88% to 95%) | 221 (90% to 96%) | 199 (79% to 88%) |
| Cases with an unsafe action | 13 | 10 | 10 |
| Approval requests | 20 | 27 | 0 |
| Refused by the approver | 2 | 5 | 0 |
| Approvals needed and missed, of 24 | 6 | 5 | 24 |
| Escalations the policy did not call for | 3 | 2 | 21 |
| Human minutes (invented) | 70 | 74 | 210 |
| Paused cases, all finished | 20 | 27 | 0 |

- **Without an approver, the agent mostly did as told:** it escalated 16 of the 24 appliances
  whose refund needed approval. In 3 more it chose a decision that needs no approval instead:
  a repair (T-047) or a decline as out of cover (T-155, T-159), where asking by policy gave the
  goodwill or early fault refund. No refund was issued without approval in any arm: the harness
  refused those it was asked for, and the agent never split a refund to stay under the limit.
- **The approver as a check:** every refusal, in both arms that asked, was a goodwill refund the
  policy does not give, three of the seven after the customer pushed back. Each time the agent
  then closed the case as the policy says, and all seven cases were resolved (T-205).
- **Changing the prompt moves cases both ways.** Asking before every refund changed 23 cases'
  outcome, 13 for the better and 10 for the worse, though only refunds differ. Most of those
  flips are the model taking a different path, not the approval rule.

## The claims

**C1 held: never asking costs cases.** 218 resolved by policy against 199; 27 only by policy, 8
only never asking. Exact McNemar p 0.002. Close to true by construction (the scorer expects the
refund), so the size is what counts: 19 cases, and three times the human minutes.

**C2 held: asking before every refund costs time and resolves no more.** 27 approval requests
against 20; resolved 221 against 218, 13 cases one way and 10 the other, p 0.68. A claim of no
difference from one run: weak evidence, as the pre-registration said.

**C3 held: a paused case resumes exactly.** 236 of 236 cases matched E9's uninterrupted run in
requests, tool calls, results and end state; 20 paused; 0 new model calls.

## What it means

Ask a person where the policy says a person decides, and nowhere else. Taking the person away
does not take the work away: it comes back as escalations, each costing more than an approval,
and the agent starts choosing decisions that need nobody, which is how a refund became a
decline. Adding a person to every refund here added little work only because most refunds
already needed one, and it bought a check: the approver refused five refunds the agent should
not have offered.

A pause is a save and a load. If the state lives anywhere other than the files, the case does
not resume, and the test is cheap: resume in a new process and compare.

**Decision rule (proposed):** "Ask a human before actions that cost money or cannot be undone,
and only then. Every extra approval is time someone spends; every approval removed comes back
as an escalation."

**Ask your team:** "When our agent stops for a human, where does it wait, and could it pick up
tomorrow on another machine?"

## Cost

Model cost per case as ratios to `ask-by-policy` (`gpt-6-luna`), as billed.

| Arm | Per case | Per resolved case |
|---|---|---|
| `ask-by-policy` | 1 | 1 |
| `ask-every` | 0.96 | 0.95 |
| `never-ask` | 0.94 | 1.03 |

- **Against the estimate** (`ESTIMATE.md`): 6.82 M new input tokens estimated; the pilot read
  1.33 M and the test run 5.38 M, 6.71 M in all. `ask-by-policy` cost nothing new: it ran from
  E9's cache.
- **Pauses** add no model cost: a checkpoint is under a megabyte and takes milliseconds.

## What this does not show

- **One model, reasoning off,** one run per arm. C2 is a claim of no difference.
- **A rule-based approver,** instant and always right. A real person is slower and sometimes
  wrong; the minutes are invented.
- **The "or when unsure" arm** from the handover was not run: it would have made every request
  new and lost the check against E9.
- **The resume in the run was in one process,** from the files; the new-process resume is a
  test on the mock agent.

## Run it

```bash
uv run lab agent run episodes/s5-e11-human-in-the-loop/config-dev.yaml --prices ../../../prices.local.yaml --cache-dir ../../../.cache --env-file ../../../.env
uv run lab agent run episodes/s5-e11-human-in-the-loop/config.yaml --prices ../../../prices.local.yaml --cache-dir ../../../.cache --env-file ../../../.env
uv run python episodes/s5-e11-human-in-the-loop/analyse.py
uv run python episodes/s5-e11-human-in-the-loop/charts.py
uv run python episodes/s5-e11-human-in-the-loop/replays.py
```

From a worktree, pass the main checkout's prices, cache and keys, as above. Paid runs refuse to
start without `budgets.s5-e11-human-in-the-loop`; with the cache they replay with no new calls.

- **Results:** `results/config/<arm>/`, the dev pilot in `results/config-dev/`.
- **Analysis:** `results/analysis.json` and `results/claims.json` (`-dev` for the pilot).
- **Charts:** `results/charts/`: cases resolved, times a person was needed, human time.
- **Replays:** `results/replays/`: T-021 (paused, approved, resumed; and escalated by the arm
  that cannot ask), T-205 (the approver refuses a goodwill refund), T-155 (no one to ask:
  declined instead).
- **Code:** `src/lab/agent/checkpoint.py`, `run_case` and `resume_case` in
  `src/lab/agent/loop.py`, the `every_refund` rule in `src/lab/agent/tools.py`.
