# S5 E5 pre-registration: Agentic RAG

Written 28 November 2026, before any model call for this episode. Later changes go in a dated
amendment at the end.

## Question

Does letting the agent decide what to search for, and how often, answer more questions than one
retrieval with the question as typed? Season 2 left "models that decide what to search for" for
later; E5 picks it up with the Season 2 reference system as the search tool.

## Questions

New questions over the Season 2 Halvard library (`datasets/halvard`), in
`datasets/halvard-multi/`, built by `build_questions.py` (`src/lab/agent/multi_questions.py`):

| Type | Test | Dev | What it needs |
|---|---|---|---|
| `two_part` | 40 | 10 | Two facts from two different documents. |
| `bridge` | 40 | 10 | Two lookups, the second depending on the first: a postcode area's region (Service policy), then that region's terms in another policy. |
| `not_found` | 20 | 5 | A bridge from a postcode area no region covers. The library cannot answer it. |
| `single` | 30 | 6 | One fact. |

- **Made in code:** facts, which facts a question joins, answers and evidence spans come from the
  Season 2 build's seeded fact plan. A model writes only each question's wording, with Season
  2's prompts, and Season 2's code checks send back any that give the answer away, miss a
  name, or name another product.
- **Kept apart from Season 2:** no two-part question joins a pair an S2 item joins; no bridge
  uses the same postcode area and region fact as an S2 bridge; no single-fact question asks a
  fact any S2 item asks; a question whose words overlap an S2 question's by 60% or more is sent
  back.
- **Label check:** the S5 label checker (`claude-haiku-5-5`) reads each answerable question with
  its reference answer and says whether the answer answers every part of it. Rejected questions
  are dropped and reported. The not-found questions are checked in code: their postcode area is
  in no region's list.
- **Generator:** `gemini-3.1-flash-lite`, the S5 data model.

## Arms

| Arm | What it is |
|---|---|
| `pipeline` | The Season 2 reference system, unchanged (`season2/reference.yaml`): the question is the search query; vector search, the public and current filter, the `gpt-6-luna` rerank, the top 5 passages, and one grounded, citing answer. |
| `agent` | `gpt-6-luna`, reasoning off, with one tool: the same retrieval, returning the same top 5 whole passages for whatever query the agent writes. The S2 grounded, citing instruction, adapted to say it may search. Up to 8 searches (`src/lab/agent/agentic_rag.py`). |
| `agent-capped` | The same agent, up to 2 searches. |

All three answer with `gpt-6-luna`, reasoning off, and are scored by the Season 2 judge
(`gemini-3.6-flash`, minimal reasoning, its fixed instructions), which reads every passage the
arm was given.

## Primary metric

A question is **right** as in Season 2: for an answerable question, the judge finds the answer
correct and faithful to the passages; for a not-found question, the answer declines.

## Claims and pass marks

- **C1, multi-part questions need the agent.** On the 80 test `two_part` and `bridge` questions,
  `agent` is right more often than `pipeline`, exact McNemar test, p below 0.05.
- **C2, single-fact questions do not.** On the 30 test `single` questions, `pipeline` is right on
  no fewer than `agent` minus 2, and its model cost per question (judge excluded) is at most
  half the agent's.
- **Reported without a pass mark:** right by type for every arm, with Wilson intervals;
  `agent-capped` against `agent` and `pipeline`; not-found questions declined; searches per
  question; how often the agent hit its cap; input and output tokens per question; cost per
  question and per right answer as ratios to the pipeline.

## Pilot

The 31 dev questions, all three arms. Nothing is tuned on test. If the pilot changes the setup,
or reads more than 1.3 times the estimate, the test run goes back for approval first.

## Spend

`build_questions.py` and `run.py` refuse to start without `budgets.s5-e5-agentic-rag`. The
estimate goes to Brendan before any call.

## Amendment 1, 28 November 2026 (after the first question build, before any arm ran)

The first build kept 110 of 161 questions; the label checker rejected 51, for two reasons.

- **Two-part questions linked their facts.** Asked for a question "that needs both facts",
  the S5 generator joined them into a difference, a total, or one timed by the other ("How many
  more working days ... compared to ..."). The reference answer, the two facts, does not give
  that, so the checker was right; 22 of 40 test two-part questions went. E5 now asks for two
  plain parts joined by "and", and a code check sends back a question that compares, adds up
  or links them, or has no "and" (`TWO_PART` and `LINKED` in
  `src/lab/agent/multi_questions.py`).
- **The checker judged invented values.** It rejected bridge and single questions because a
  value looked implausible ("201 minutes", "58 working days"). The library's values are
  planted by design, so its instruction now says never to judge plausibility, and that a
  postcode question is answered by naming the service team and then its region's terms.

The questions are rebuilt with both changes; the arms, claims, cases and estimate are
unchanged. Questions the checker still rejects are dropped and reported.
