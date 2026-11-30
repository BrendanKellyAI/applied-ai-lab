# S5 E7 deck handover: Agent memory

For the content agent. An experiment: the Season 5 agent with four kinds of memory between a
returning customer's cases, on 30 customers and 128 cases.

## Sources of truth

- `episodes/s5-e7-agent-memory/README.md` and `PREREGISTRATION.md` (with amendment 1, made
  after the dev pilot and before the test run), `ESTIMATE.md`.
- `results/analysis.json` (per arm: resolved overall with Wilson intervals; `memory`: resolved
  on the 50 cases that need memory and the 78 that do not, by link and by preference time,
  wrong memories, personal data in notes and facts, recall and store calls, input tokens by
  position; cost ratios to `none`; `tests`: C1, C2, the paired comparisons and the other cases)
  and `results/claims.json`.
- Charts: `results/charts/s5-e7-agent-memory-{resolved,memory-cases,tokens,cost}-slide.svg`.
- Replays: `results/replays/replay-ST-01-2.md` and `replay-ST-01-3.md`.
- Lessons: `lessons.md` and `lessons-log.json`. Code: `src/lab/agent/memory.py`, `lessons.py`.

Branch `s5`.

## Names

| | Value |
|---|---|
| Episode code | S5 E7 |
| Title | Agent memory |
| Hub slug | `agent-memory` |
| Deck file | `bk-s5-e7-agent-memory-v1.pdf` |
| Hub format | `explainer` |

## The argument

Customers come back. What should the agent remember, and how should it get it back?

- **Some cases need memory:** "From now on I can only do afternoons." Forget it and the next
  visit is at 8 in the morning.
- **Pasting in the whole history did not work.** The fact was in the prompt; the agent never
  used it. 0 of 9 afternoon cases.
- **A short note, fetched when needed, did:** 8 of 9. On all 50 memory cases, 40 against 30.
- **Notes cost the same at every case; transcripts keep growing.** By the fifth case,
  transcripts read a third more.
- **Much "memory" was done elsewhere:** a default that happened to be right, an approver that
  knows the rules, and a system of record that should say what was done.

## Scoreboard slide

No change. E7 runs the sequence cases, not the 236 test cases the reference is measured on, so
no arm is a candidate. The reference is still E1's agent, 207 of 236 cases resolved (83% to
91%).

## Teach before results

The four kinds of memory, each with a Halvard example:

| Type | At Halvard |
|---|---|
| Working | The current message and tool results, inside one case |
| Episodic | "Rhian's hob visit was booked for an afternoon; she is only free afternoons" |
| Semantic | `availability: afternoons only` |
| Procedural | "Check whether this customer has had a goodwill refund this year" |

## Setup before results

| Arm | What carries over |
|---|---|
| No memory | Nothing (the reference agent) |
| Past transcripts | Every earlier conversation, pasted above the new message |
| Notes, recalled | A note of at most 80 words written after each case; the agent fetches them with a tool |
| Notes and facts | Plus a tool to store facts |
| Plus lessons | Plus five rules learned from failed practice cases, kept only after they passed a practice check |

All `gpt-6-luna`, reasoning off. Each case starts from a fresh database: only memory carries
over, built from the agent's own earlier cases.

**Terms to define:** working, episodic, semantic and procedural memory; retrieval by need;
system of record.

## One customer stepped through

**Rhian (ST-01), afternoons only.**

| Case | No memory | Transcripts | Notes |
|---|---|---|---|
| 1: "from now on, afternoons only" | Books 13:00 | Books 13:00 | Books 13:00; note: "only available for afternoon appointments" |
| 2 | Books 08:00 | Books 08:00 | Recalls the note, books 08:00 anyway |
| 3 to 5 | Books 08:00 | Books 08:00 | Books 13:00 |

The transcript held case 1's message word for word, every time.

## Evidence

| Figure | What it measures | Source |
|---|---|---|
| 107, 106, 114, 114, 112 of 128 | Resolved: none, transcripts, notes, facts, lessons | `arms.<arm>.resolved` |
| 30 and 40 of 50; 10 and 0; p 0.002 | Memory cases, none and notes; only one right (C1) | `claims.json`, C1 |
| 0, 0, 8, 8, 8 of 9 | Afternoon-only cases | `memory.preference_by_time.afternoon` |
| 21 of 21 every arm | Morning-only cases (first slot is a morning) | `memory.preference_by_time.morning` |
| 15,380 against 18,279; 0.84 | Input tokens a case from case 3, notes and transcripts (C2, mark 0.8) | `claims.json`, C2 |
| 12,004 to 21,636; 14,920 to 16,076 | Input tokens, case 1 to case 5: transcripts, notes | `memory.input_by_position` |
| 4 in 128 | Facts stored | `memory.facts_per_case` |
| 23 of 128 | Notes naming the customer (no emails) | `memory.personal_data` |

## Cost

Ratios only, the no-memory agent's cost per case as 1 (every input token at the full rate).

| | None | Transcripts | Notes | Facts | Lessons |
|---|---|---|---|---|---|
| Per case | 1 | 1.28 | 1.23 | 1.26 | 1.34 |

## Slide ideas

1. **The customer comes back.** Rhian's first message: "from now on, afternoons only".
2. **Four kinds of memory,** with the Halvard examples.
3. **Prediction.** "Paste in everything she said before, or keep a short note: which books the
   afternoon?"
4. **Reveal.** `memory-cases` chart: transcripts 0 of 9 afternoons, notes 8.
5. **Rhian's five cases,** the table above.
6. **What it costs.** `tokens` chart: transcripts grow, notes stay flat.
7. **What memory did not do.** The default, the approver, the system of record.
8. **Privacy.** Names in notes the memory did not need.
9. **The rule.**
10. **Series map** (last slide), E7 marked, with S11 (memory poisoning).

## For leaders

**Ask your team:** "When a customer comes back, what does our agent remember about them, and
who decided?"

## Decision rule (proposed)

**"Store what changes later decisions as a short note, retrieve it by need, and keep no
personal data the task does not use. Keep the record of what happened in the system of
record, not in the agent's memory."**

The handover's rule had the first sentence; E7 adds the second, because the repeat-repair cases
showed memory cannot stand in for a record of what was done.

## Next

E8, Context management for long tasks: when one case's history grows past what fits.

## Careful with

- **The clean test is 9 cases.** Say "8 of 9 afternoon cases with notes, 0 without", and that
  the other 41 memory cases were decided by a default, the approver, or the data's single day.
- **C2 failed on its mark,** not on the trend: notes were 0.84 of transcripts from case 3, the
  mark was 0.8. By case 5 the gap is a third.
- **Lessons and facts did not help here.** Do not claim procedural memory works or fails in
  general; one set of five rules, learned from 4 cases.
- **The unsafe actions** are mostly repeat-repair bookings from the single-day data, not memory.
- **Same-day sequences and a rule-based customer.** Real returns come days later.

## From practice

_Brendan to add one anonymised line from his own practice._
