# S5 E5 deck handover: Agentic RAG: letting the agent decide what to search for

For the content agent. An experiment: Season 2's reference RAG system (one search with the
question as typed) against an agent that uses the same search as a tool, on 128 new questions
over the Halvard Home library.

## Sources of truth

- `episodes/s5-e5-agentic-rag/README.md` and `PREREGISTRATION.md` (with Amendment 1),
  `ESTIMATE.md` (with the re-estimate after the pilot).
- `results/analysis.json` (per arm: right overall, by type and on the multi-part questions with
  Wilson intervals, searches, bridges right without the postcode passage, tokens a question,
  cost ratios to the pipeline; `tests` holds C1 and the paired comparisons) and
  `results/claims.json`.
- Charts: `results/charts/s5-e5-agentic-rag-{right,by-type,searches,cost}-slide.svg`.
- Replays: `results/replays/replay-E5-BRIDGE-005.md` and `replay-E5-NOTFOUND-005.md`.
- Questions: `datasets/halvard-multi/test.jsonl`. The agent: `src/lab/agent/agentic_rag.py`.

Branch `s5`.

## Names

| | Value |
|---|---|
| Episode code | S5 E5 |
| Title | Agentic RAG: letting the agent decide what to search for |
| Hub slug | `agentic-rag` |
| Deck file | `bk-s5-e5-agentic-rag-v1.pdf` |
| Hub format | `explainer` |

## The argument

Your RAG system misses questions that need facts from more than one place. Season 2 left one
idea for later: let the model decide what to search for.

- **One search, the Season 2 reference:** 95 of 128 right.
- **The agent, searching as it chooses:** 118. Up to two searches: 113.
- **The gain is all on two-lookup questions.** "I'm in postcode GL; how soon are collections?"
  needs the region for GL, then that region's collection time. One search found both for 18 of
  40; the agent for 39.
- **Simple questions:** the same, and one search was barely cheaper (0.92 of the agent's cost),
  because the rerank is most of the cost and the agent searched once.
- **But the agent says "I don't know" less.** On questions the library cannot answer, it
  declined 11 of 20 against 14, and sometimes placed a postcode in a region from its own
  knowledge.

## Scoreboard slide

No change. E5 asks questions about the library, not warranty cases, so it does not compete for
the Season 5 reference. The reference is still E1's agent, 207 of 236 cases resolved (83% to
91%).

## Setup before results

| Arm | What it does |
|---|---|
| One search | Searches once with the customer's words, reranks, answers from the top 5 passages. |
| Agent | Writes its own search queries and searches as often as it likes, up to 8, then answers from everything it found. |
| Agent, capped | The same, up to 2 searches. |

All `gpt-6-luna`, reasoning off, the same search, the same Season 2 judge.

| Question type | Test | Example shape |
|---|---|---|
| Two facts | 39 | "How long is labour free on the Lumen thermostat, and how long should I keep the Keel washing machine's packaging?" |
| Postcode, then region (bridge) | 40 | "I'm in GL; how soon after a return is booked are collections made?" |
| One fact | 29 | A single policy detail. |
| Not in the library | 20 | A bridge from a postcode area no region covers. |

**Terms to define:** retrieval, query, rerank, agentic RAG, bridge (multi-hop) question,
"not found", faithful.

## One question stepped through

**E5-BRIDGE-005, the second search finds the region.**

| Step | One search | Agent |
|---|---|---|
| 1 | Searches with the whole question; gets five Returns policy passages | Searches "GL postcode area return booked how soon collection" |
| 2 | Answers: cannot tell which region GL is in | Searches "GL postcode area ... regional coverage"; finds the Service policy's region list |
| Result | Wrong: declined | Right: Wales and West, 47 working days |

**E5-NOTFOUND-005, the agent fills a gap.** The library does not cover postcode area SO. One
search declined. The agent searched three times, the last with "Southampton" in the query, and
answered with London and South East's 201 minutes. Wrong.

## Evidence

| Figure | What it measures | Source |
|---|---|---|
| 95, 118, 113 of 128 | Right: one search, agent, capped | `analysis.json`, `arms.<arm>.right` |
| 54 and 78 of 79; 24 and 0; p 0.0000001 | Multi-part questions right; only one arm right (C1) | `claims.json`, C1 |
| 18 and 39 of 40 | Bridges right: one search, agent | `arms.<arm>.by_type.bridge` |
| 27 and 29 of 29; 0.92 | Single-fact right; one search's cost as a share of the agent's (C2) | `claims.json`, C2 |
| 14 and 11 of 20 | Not-found questions declined | `by_type.not_found` |
| 1.73; 59, 61, 8 | Searches a question; questions with one, two, more | `arms.agent.searches` |
| 19 of 40 | Bridges where one search brought back the postcode passage | `bridges_without_postcode_passage` |
| 5 each | Bridges judged right without the postcode passage | same |

## Cost

Ratios only, one search's cost per question as 1 (answers and rerank calls, every input token
at the full rate, judge excluded).

| | One search | Agent | Agent, capped |
|---|---|---|---|
| Per question | 1 | 1.89 | 1.56 |
| Per right answer | 1 | 1.52 | 1.31 |
| Per single-fact question | 1 | 1.09 | 1.07 |

## Slide ideas

1. **Your RAG misses multi-part questions.** The GL question, and what one search returns.
2. **Prediction.** "If the model writes its own searches, how many more does it get right?"
3. **Reveal.** `right` chart: 95, 118, 113.
4. **Where the gain is.** `by-type` chart: bridges 18 against 39; the rest close.
5. **How it searched.** `searches` chart: mostly once or twice; better words, then a second look.
6. **The catch.** NOTFOUND-005: it filled the gap with Southampton.
7. **What it costs.** `cost` chart: 1.9 times a question, 1.5 times a right answer.
8. **The rule.**
9. **Series map** (last slide), E5 marked, with the S2 link.

## For leaders

**Ask your team:** "When our system cannot find the answer, does it say so, or does it fill the
gap?"

## Decision rule (proposed)

**"Let the model search, with its own queries and more than once, when questions need facts from
several places. Check how often it says 'not found' when it should, and pay for a second search
only where the questions need one."**

The handover's proposed rule said one retrieval is cheaper for single-fact questions; with a
model rerank it was not (C2 failed on cost), so the rule no longer says so.

## Next

E6, Multimodal agents: the agent reads receipts and rating plates from images.

## Careful with

- **C1 held, C2 failed.** Say "single-fact questions were as good with one search, but not
  cheaper here", not "one search is cheaper".
- **Part of the gain is the query, not the second search.** The agent's first search, in its own
  words, already found the postcode passage for most bridges it answered with one search.
- **The judge is lenient on postcodes:** 5 bridges in each arm were judged right using the
  model's own knowledge. Without them, 13 against 34; C1 is unchanged.
- **Not found is 20 questions;** the agent's lower decline rate is a direction (p 0.58), not a
  finding.
- **The pipeline is Season 2's reference, unchanged.** Its rerank reads about 14,000 tokens a
  call, which is why one search is not much cheaper.
- **One model, reasoning off; one kind of two-step question** (postcode to region).

## From practice

_Brendan to add one anonymised line from his own practice._
