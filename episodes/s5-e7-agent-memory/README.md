# S5 E7: Agent memory

The same customer writes again. E7 gave the Season 5 agent four kinds of memory between a
customer's cases and ran 30 customers, 128 cases in order. Claims and pass marks are in
[`PREREGISTRATION.md`](PREREGISTRATION.md), with one amendment made after the dev pilot and
before the test run.

**Result: short notes the agent fetched when it needed them fixed the cases that needed
memory. Pasting in the whole history fixed none, cost more from the third case on, and kept
growing. Stored facts and learned lessons added nothing on top of the notes.**

- **Memory where it is needed (C1 held):** on the 50 cases that depend on memory, the agent
  with notes resolved 40 and the agent with none 30: 10 cases only the notes got right, none
  the other way (exact McNemar p 0.002).
- **Transcripts did not work:** with every earlier conversation pasted above the new message,
  the agent resolved 31 of the 50, one more than with no memory. The customer's "only
  afternoons from now on" was there in the prompt; the agent never booked an afternoon.
- **Notes against transcripts (C2 failed):** from a customer's third case on, notes read 0.84
  of the tokens transcripts read, against a mark of 0.8. Notes cost about the same at every
  case; transcripts grow with every case, from 12,000 tokens at the first to 21,600 at the
  fifth. The resolved half held: 40 against 31.
- **Facts and lessons:** a `remember_fact` tool was used 4 times in 128 cases, and lessons
  learned on dev resolved the same 40. Neither beat the notes.
- **Privacy:** no note or fact held the customer's email, but 23 of 128 notes named the
  customer, which the memory did not need.

## Four kinds of memory

| Type | What it is | At Halvard |
|---|---|---|
| Working | What the agent holds within one case: the conversation so far | The current customer's message and the tool results |
| Episodic | What happened in earlier cases | "Rhian's hob repair was booked for an afternoon; she is only free afternoons" |
| Semantic | Facts that stay true | `availability: afternoons only` |
| Procedural | How to do the job, learned from mistakes | "Check whether this customer has had a goodwill refund this year" |

## The design

| Arm | Memory | What carries over |
|---|---|---|
| `none` | None | Nothing. Season 5's reference agent. |
| `transcripts` | Working, stretched | Every earlier conversation with the customer (message, tool calls and results, reply), pasted above the new message. |
| `episodic` | Episodic | After each case one call writes a note of at most 80 words for a colleague. The agent reads the customer's notes with `recall_customer_history`, as its instructions say to before acting. |
| `semantic` | Plus semantic | Notes, plus a `remember_fact` tool for facts that should change later cases; recall returns both. |
| `procedural` | Plus procedural | As `semantic`, plus five rules learned from `semantic`'s failed dev cases ([`lessons.md`](lessons.md)). |

- **Cases:** the frozen sequences, 30 test customers with 3 to 5 cases each. Each case still
  runs against a fresh copy of the world, so nothing an earlier case did is in the database;
  only the arm's memory, built from the agent's own earlier cases, carries over.
- **Three links:** a time preference stated once ("from now on, only afternoons"); a goodwill
  refund already used this year; the same fault a third time, which gets a replacement.
- **Depends on memory:** a later case whose right outcome differs from what the policy gives
  with nothing remembered, computed by code: 50 of 128.
- **Lessons:** one call read `semantic`'s 4 failed dev cases and wrote five general rules; code
  refuses rules naming a person, email, serial, order or case (none was refused). They went to
  test only because `procedural` resolved as many dev cases as `semantic` (32 of 36).
- **Model:** `gpt-6-luna`, reasoning off, every arm and every note.

## Results

| Arm | Resolved of 128 | Wilson 95% | Need memory (50) | Afternoons only (9) | Other cases (78) | Input tokens a case |
|---|---|---|---|---|---|---|
| `none` | 107 | 76% to 89% | 30 | 0 | **77** | 11,713 |
| `transcripts` | 106 | 75% to 88% | 31 | 0 | 75 | 15,702 |
| `episodic` | **114** | 82% to 93% | **40** | **8** | 74 | 15,131 |
| `semantic` | **114** | 82% to 93% | 39 | **8** | 75 | 15,960 |
| `procedural` | 112 | 81% to 92% | **40** | **8** | 72 | 16,397 |

- **Against `none` on the 50 memory cases, Holm adjusted across five:** `semantic` 9 to 0
  (p 0.016), `procedural` 10 to 0 (p 0.010), `transcripts` 2 to 1 (p 1). Against `episodic`,
  `semantic` lost one and `procedural` none (p 1 each).
- **On the 78 cases that need no memory,** `episodic` lost 4 that `none` resolved and won 1
  (p 0.38). Three of the four were a customer's first case, where the notes were empty: the
  extra recall step, not a wrong memory.

**What the 50 memory cases really tested.** The dev pilot showed, and amendment 1 recorded
before the test run, that most of them do not test memory in practice:

| Link | Cases | `none` | Notes | Why |
|---|---|---|---|---|
| Mornings only | 21 | 21 | 21 | The first free slot is a morning, so forgetting does no harm. |
| Afternoons only | 9 | 0 | 8 | The real test: only memory books an afternoon. |
| Goodwill used | 10 | 9 | 10 | The approver refuses a second goodwill refund, so the agent declines anyway. |
| Same fault a third time | 10 | 0 | 1 | Every case happens on the same day, so the earlier "repairs" are visits booked for tomorrow. With notes the agent mostly booked another repair; once it replaced. |

So the clean test is the 9 afternoon cases: no memory 0, transcripts 0, every kind of note 8.

**Why transcripts failed.** The preference sat in the first message of a long block of earlier
conversations, above the new one. The agent read the new message and the tools, and booked the
first free slot, every time. A note made the same fact short, recent and fetched on purpose:
"She is only available for afternoon appointments; check this when arranging future visits."
(`results/replays/replay-ST-01-3.md`).

**Notes are not enough on their own.** The one afternoon case notes missed was the first after
the preference: the agent recalled "only available for afternoon appointments" and booked 08:00
anyway; its own note then said to "review whether this booking needs rescheduling"
(`results/replays/replay-ST-01-2.md`). From the next case on it booked 13:00.

**Facts were hardly used.** Told to store what should change later cases, the agent stored 4
facts in 128 cases: two morning preferences and two notes on a fault coming back.
The notes did the work.

**Lessons.** The five rules learned on dev (repeat failures, duplicate bookings, prior repair
history, goodwill approval, matching the decision to the action) did not change cases resolved.
Cases with an unsafe action fell from 9 for `semantic` to 3 for `procedural`, but most unsafe
actions here are the repair-failed bookings, so treat that as unexplained.

**Wrong memories used:** at most 2 cases an arm, and `none` had 1, so the measure did not find
memory misleading the agent here.

**Personal data:** notes named the customer in 23 of 128 cases for `episodic` (13 and 17 for
the other note arms); no note or fact held an email. The memory is already filed per customer,
so the name is not needed.

## The claims

**C1 held: memory is needed where a case depends on it.** On the 50 dependent test cases,
`episodic` resolved 40 and `none` 30; 10 only with notes, none only without. Exact McNemar
p 0.002, below 0.05.

**C2 failed: notes cost less than transcripts.** On the 68 test cases at position 3 or later,
`episodic` read 15,380 input tokens a case and `transcripts` 18,279: 0.84, above the mark of
0.8. The second half held: `episodic` resolved 40 dependent cases, `transcripts` 31, not fewer
than 31 less 3.

## What it means

An agent that handles the same customer more than once needs memory, but the form matters more
than the amount. A short note, written when a case closes and fetched at the start of the next,
fixed every afternoon case but one. The whole history, pasted in, fixed none: the fact was in
the prompt, and the agent did not use it.

Notes have a fixed cost (a note call per case, a recall call, about 3,400 tokens) and do not
grow; transcripts start cheaper and grow with every case. By a customer's third case notes are
cheaper, and by the fifth transcripts cost a third more.

Much of what looked like memory work was done elsewhere: a default that happens to be right,
and an approver that knows the rules. The repair-failed cases show the other side: memory that
says "a visit is booked for tomorrow" is not the same as a record that says "the repair was
done", and only the system of record can say that.

**Decision rule (proposed):** "Store what changes later decisions as a short note, retrieve it
by need, and keep no personal data the task does not use. Keep the record of what happened in
the system of record, not in the agent's memory."

**Ask your team:** "When a customer comes back, what does our agent remember about them, and
who decided?"

## Cost

Model cost per case as ratios to `none` (`gpt-6-luna`, the notes included).

| Arm | Every input token at the full rate | As billed | Per resolved case, as billed |
|---|---|---|---|
| `none` | 1 | 1 | 1 |
| `transcripts` | 1.28 | 1.31 | 1.32 |
| `episodic` | 1.23 | 1.20 | 1.13 |
| `semantic` | 1.26 | 1.15 | 1.08 |
| `procedural` | 1.34 | 1.31 | 1.25 |

- **Input tokens by position** (case 1 to 5): `transcripts` 12,004, 13,560, 16,246, 18,610,
  21,636; `episodic` 14,920, 14,779, 14,706, 15,792, 16,076; `none` about 11,700 throughout.
- **Against the estimate** (`ESTIMATE.md`): the test run read 9.23 M input tokens against
  10.1 M; the dev pilot 1.97 M against 2.14 M, and the gate 0.60 M against 0.66 M.

## What this does not show

- **One model, reasoning off,** one run per arm.
- **Nine clean cases.** The afternoon preference is the only link where memory alone decides;
  morning preferences, goodwill and repeat repairs were decided by a default, the approver, or
  the data's single day.
- **Same-day sequences.** A real customer's second case comes days later, after the visit.
- **A rule-based customer** who never restates the preference.
- **Poisoned memory.** Nothing here tried to write a false note. S11 covers memory poisoning.

## Run it

```bash
uv run lab agent estimate episodes/s5-e7-agent-memory/config.yaml
uv run lab agent run episodes/s5-e7-agent-memory/config-dev.yaml --prices ../../../prices.local.yaml --cache-dir ../../../.cache --env-file ../../../.env
uv run python episodes/s5-e7-agent-memory/learn_lessons.py learn --prices ../../../prices.local.yaml --cache-dir ../../../.cache --env-file ../../../.env
uv run lab agent run episodes/s5-e7-agent-memory/config-dev-procedural.yaml --prices ../../../prices.local.yaml --cache-dir ../../../.cache --env-file ../../../.env
uv run python episodes/s5-e7-agent-memory/learn_lessons.py gate
uv run lab agent run episodes/s5-e7-agent-memory/config.yaml --prices ../../../prices.local.yaml --cache-dir ../../../.cache --env-file ../../../.env
uv run python episodes/s5-e7-agent-memory/analyse.py
uv run python episodes/s5-e7-agent-memory/charts.py
uv run python episodes/s5-e7-agent-memory/replays.py
```

From a worktree, pass the main checkout's prices, cache and keys, as above. Paid runs refuse to
start without `budgets.s5-e7-agent-memory`; with the cache they replay with no new calls.

- **Results:** `results/config/<arm>/`, the dev pilot in `results/config-dev/` and the gate in
  `results/config-dev-procedural/`.
- **Lessons:** `lessons.md` and `lessons-log.json` (the failed dev cases used, the raw text,
  the gate).
- **Analysis:** `results/analysis.json` and `results/claims.json` (`-dev` for the pilot).
- **Charts:** `results/charts/`: resolved, memory cases, tokens by position, cost.
- **Replays:** `results/replays/`: ST-01-2 (recalled and ignored) and ST-01-3 (transcripts
  against notes).
- **Code:** `src/lab/agent/memory.py` (the store, the tools, the notes) and `lessons.py`.
