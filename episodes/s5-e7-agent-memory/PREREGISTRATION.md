# S5 E7 pre-registration: agent memory

Written 30 November 2026, before any model call for this episode. Later changes go in a dated
amendment at the end.

## Question

When the same customer writes again, what should the agent remember from earlier cases, how
should it fetch it, and what does it cost?

## The sequences

The frozen sequences (`datasets/halvard-cases/cases/sequences-{test,dev}.jsonl`): one customer,
three to five cases in order, linked one of three ways:

- **Preference:** in the first case the customer says they can only do mornings (or
  afternoons) from now on. It is not in the database; every later booking must respect it.
- **Goodwill:** an early case pays a goodwill refund; a later out-of-cover case cannot have
  another within a year, so it is declined.
- **Repair failed:** the same fault is reported three times; the third report gets a
  replacement, not another repair.

Each case runs against a fresh copy of the world, as in every Season 5 episode, so nothing an
earlier case did is in the database. What carries over is the arm's memory, built from the
agent's own earlier cases in the same sequence, never from the expected outcomes. A customer's
cases run in order; different customers run in parallel.

**Depends on memory:** a case at position 2 or later whose expected outcome (decision, reason,
or the visit's time of day) differs from what the policy gives with nothing remembered,
computed by code from the case facts. Test: 50 of 128 (30 preference, 10 goodwill, 10 repair
failed). Dev: 19 of 36.

## Arms

All `gpt-6-luna`, reasoning off, the reference agent's tools and settings
(`season5/reference.yaml`), with only memory changed (`src/lab/agent/memory.py`).

| Arm | Memory type | What carries over |
|---|---|---|
| `none` | None | Nothing. The reference agent. |
| `transcripts` | Working memory, stretched | Every earlier case's conversation (the message, each tool call and result, the reply) pasted above the new message. |
| `episodic` | Episodic | After each case one call (no tools) writes a note of at most 80 words for a colleague. The agent reads this customer's notes with a `recall_customer_history` tool, and its instructions say to call it before acting. |
| `semantic` | Episodic and semantic | As `episodic`, plus a `remember_fact` tool that stores a key and value for this customer; recall returns the facts with the notes. The instructions say to store what should change later cases. |
| `procedural` | Plus procedural | As `semantic`, plus a lessons file: up to five general rules learned from `semantic`'s failed dev cases (`learn_lessons.py`), appended to the instructions. |

**Lessons, and their gate.** After the dev pilot, one call (`gpt-6-luna`) reads `semantic`'s
failed dev cases (the message, what the agent did, what the scorer found) and writes at most
five general rules. A rule naming an email, serial, order or case number is refused by code.
`procedural` then runs on dev; the lessons go to test only if `procedural` resolves at least as
many dev cases as `semantic`. If not, `procedural` is dropped from the test run and the failed
gate is reported. Every rule, kept or refused, is logged in `lessons-log.json`. Nothing is
learned from test.

## Cases

- **Pilot:** the 10 dev sequences, 36 cases (`config-dev.yaml`), then the lessons and their
  dev gate (`config-dev-procedural.yaml`). Nothing else is tuned.
- **Full run:** the 30 test sequences, 128 cases (`config.yaml`), each once per arm.

## Measures

- **Resolved**, as in E1 (`src/lab/agent/score.py`): overall, on the 50 cases that depend on
  memory, on the other 78, and by link.
- **Tokens per case:** input and output, overall and by position in the sequence, with the note
  calls counted in the case they follow.
- **Wrong memory used:** on a case that does not depend on memory, an action a memory would
  explain and the case does not call for: a visit booked at a time of day when none was asked
  for; an out-of-cover decline where a goodwill refund was due; a repeat-repairs replacement
  where a repair was due.
- **Personal data stored:** facts and notes holding the customer's name or email, which the
  memory does not need (it is already kept per customer).
- **Memory use:** recall calls a case, facts stored a case.

## Claims and pass marks

- **C1, memory is needed where a case depends on it.** On the 50 test cases that depend on
  memory, `episodic` resolves more than `none`, exact McNemar test on the paired cases, p below
  0.05.
- **C2, notes cost less than transcripts.** On test cases at position 3 or later, `episodic`
  reads no more than 0.8 times the input tokens a case that `transcripts` reads, and resolves
  no fewer of the 50 dependent cases than `transcripts` less 3.
- **Reported without a pass mark:** resolved overall, on dependent and other cases, and by link
  for every arm, with Wilson intervals; `transcripts`, `semantic` and `procedural` against
  `none` on dependent cases, and `semantic` and `procedural` against `episodic`, exact McNemar,
  Holm adjusted across the five; wrong memory used; personal data stored; tokens by position;
  cost per case and per resolved case as ratios to `none`; the lessons and their gate.

## The reference

No arm is a candidate: E7 runs the sequence cases, not the 236 test cases the reference is
measured on.

## Spend

`lab agent estimate` gives the tokens (`ESTIMATE.md`). No call is made before Brendan approves,
and the runs refuse to start without `budgets.s5-e7-agent-memory`. From the worktree, every run
passes the main checkout's prices, cache and keys (`--prices ../../../prices.local.yaml
--cache-dir ../../../.cache --env-file ../../../.env`).
