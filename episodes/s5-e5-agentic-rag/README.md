# S5 E5: Agentic RAG: letting the agent decide what to search for

Season 2's reference system searches once, with the question as the customer typed it, and
answers from the top five passages. E5 gave the same retrieval to an agent as a tool, to search
with its own words as often as it chose, and asked both 128 new questions over the Season 2
Halvard library. Claims and pass marks are in [`PREREGISTRATION.md`](PREREGISTRATION.md), with
Amendment 1.

**Result: the agent answered 118 of 128 questions right, the one-search pipeline 95. The whole
gain is on questions that need two lookups; on single-fact questions the pipeline was nearly
as good but not cheaper. The agent was worse at saying "the library does not say".**

- **Multi-part questions (C1 held):** agent 78 of 79, pipeline 54. Every one of the 24
  differences went the agent's way (exact McNemar p below 0.000001).
- **Postcode, then region:** this is where the pipeline fell down: 18 of 40 against the agent's
  39. The pipeline's single search rarely brought back the passage that maps a postcode area to
  its region.
- **Single-fact questions (C2 failed):** pipeline 27 of 29, agent 29, inside the 2-question
  margin. But the pipeline cost 0.92 of the agent per single-fact question, not half or less:
  its rerank call, which reads 20 candidate passages, is most of the cost of either arm.
- **Not in the library:** the agent declined 11 of 20, the pipeline 14 (p 0.58). When the agent
  did not find a postcode area, it often placed it in a region from its own knowledge of the
  UK.
- **Cost:** the agent cost 1.9 times the pipeline per question and 1.5 times per right answer.
  Capping it at two searches cost 1.6 times, and answered 113.

## The design

| Arm | What it is |
|---|---|
| `pipeline` | The Season 2 reference system, unchanged (`season2/reference.yaml`): the question is the search query; vector search, the public and current filter, the `gpt-6-luna` rerank, the top 5 passages, one grounded, citing answer. |
| `agent` | `gpt-6-luna`, reasoning off, with one tool, `search_knowledge_base`: the same retrieval, returning the same top 5 whole passages for whatever query it writes. The S2 grounded, citing instruction, adapted to say it may search. Up to 8 searches (`src/lab/agent/agentic_rag.py`). |
| `agent-capped` | The same agent, up to 2 searches. |

- **Questions** (`datasets/halvard-multi/`, built by `build_questions.py` with
  `src/lab/agent/multi_questions.py`): facts, answers and evidence come from the Season 2
  build's seeded fact plan; `gemini-3.1-flash-lite` wrote only the wording, Season 2's code
  checks and E5's own sent back questions that gave the answer away or overlapped a Season 2
  question, and `claude-haiku-5-5` checked every answerable question against its reference
  answer. 158 of 161 planned questions were kept: one could not be worded, two were rejected.
  The test split has 39 two-fact questions, 40 postcode-then-region (bridge) questions, 29
  single-fact questions and 20 not-found questions.
- **Not found:** a bridge from a postcode area no region covers (for example SO or OX). The
  library cannot answer; the right answer says so.
- **Right:** as in Season 2. The Season 2 judge (`gemini-3.6-flash`) reads the question, the
  reference answer, the answer and every passage the arm was given. An answerable question is
  right if the answer is correct and faithful to the passages; a not-found question is right if
  the answer declines.
- **Pilot:** the 30 dev questions. It changed nothing in the setup, but it read more tokens than
  the dry run (rerank calls read about 13,900 tokens, not E1's 5,900), so the test run went back
  for approval first (`ESTIMATE.md`).

## Results

| Arm | Right of 128 | Wilson 95% | Two facts (39) | Bridge (40) | One fact (29) | Not found (20) | Searches a question |
|---|---|---|---|---|---|---|---|
| `pipeline` | 95 | 66% to 81% | 36 | 18 | 27 | **14** | 1 |
| `agent` | **118** | 86% to 96% | **39** | **39** | **29** | 11 | 1.73 |
| `agent-capped` | 113 | 82% to 93% | 38 | 37 | **29** | 9 | 1.57 |

- **Paired, all 128 questions, Holm adjusted:** agent against pipeline, 31 against 8 (p 0.0009);
  capped against pipeline, 30 against 12 (p 0.016); agent against capped, 8 against 3 (p 0.23).
- **Searches:** the agent searched once for 59 questions, twice for 61, and more for 8; it used
  all 8 once, on a not-found question. Capped at two, it hit the cap on 73 questions.

**Why the pipeline missed bridges.** A bridge question names a postcode area and asks about a
region's terms, such as collection times. The region's terms are in one policy; the list of
postcode areas for each region is in the Service policy. The pipeline searched once with the
whole question, and its five passages held a Service policy passage for only 19 of 40 bridges.
The agent's own queries were short and keyword-led ("GL postcode area return booked how soon
collection"), and its first search already brought back a Service policy passage for 21 of the
25 bridges it answered with one search; for the rest it searched again, for the postcode area
itself (`results/replays/replay-E5-BRIDGE-005.md`). So the gain is partly a better query and
partly a second search.

**Why the agent declined less.** On the 9 not-found questions it got wrong, the agent always
gave a figure. Several times it placed the postcode area in a region itself (SO and RG in
London and South East, TR in Wales and West), from its own knowledge of UK geography, after
searches that did not say so (`results/replays/replay-E5-NOTFOUND-005.md`). The pipeline gave
a figure 6 times. Searching more gave the agent more passages that looked close, and more
chances to fill the gap.

**The judge is lenient on postcodes.** Each arm had 5 bridges judged right although it was
never given the passage that maps the postcode area to its region: the model knew, for
example, that ML is in southern Scotland, and the judge passed the answer as faithful. Leaving
those out, the pipeline answered 13 bridges and the agent 34; C1 is unchanged.

## The claims

**C1 held: multi-part questions need the agent.** On the 79 test two-fact and bridge questions
(40 planned; one two-fact question could not be worded), the agent was right on 78 and the
pipeline on 54: 24 questions only the agent got right and none only the pipeline. Exact
McNemar p 0.0000001, below 0.05.

**C2 failed: single-fact questions do not need the agent.** The accuracy half held: the pipeline
was right on 27 of 29, no fewer than the agent's 29 less 2. The cost half failed: the
pipeline's model cost per single-fact question was 0.92 of the agent's, against a mark of 0.5
or less. On those questions the agent always searched once, so both arms paid for one
rerank call, and the rerank reads about 14,000 tokens a call against the answer's 4,000.

## What it means

When a question needs two lookups, and the second depends on what the first found, one search
with the customer's words is not enough. Letting the model write its own queries, and search
again, answered 39 of 40 such questions against 18. On two-fact and single-fact questions it
was a little better, by margins too small to detect.

It is not free, and it changes how the system fails. The agent costs about twice as much a
question. And an agent that keeps searching for an answer is readier to supply one: it said
"not found" less often, and filled the gap from its own knowledge.

One search is not much cheaper for simple questions here, because the rerank dominates the cost
and the agent usually searched once. A system without a model rerank would show a larger
difference.

**Decision rule (proposed):** "Let the model search, with its own queries and more than once,
when questions need facts from several places. Check how often it says 'not found' when it
should, and pay for a second search only where the questions need one."

**Ask your team:** "When our system cannot find the answer, does it say so, or does it fill the
gap?"

## Cost

Model cost per question, as ratios to the pipeline: `gpt-6-luna` for the answers and the rerank
calls, every input token at the full rate (the run's cache hits depended on earlier runs, not on
the arm). The judge and the query embeddings are left out.

| Arm | Per question | Per right answer | Per single-fact question | Per multi-part question |
|---|---|---|---|---|
| `pipeline` | 1 | 1 | 1 | 1 |
| `agent` | 1.89 | 1.52 | 1.09 | 1.70 |
| `agent-capped` | 1.56 | 1.31 | 1.07 | 1.70 |

Tokens a question:

| Arm | Answer input | Answer output | Rerank input | Judge input |
|---|---|---|---|---|
| `pipeline` | 3,989 | 40 | 14,260 | 4,376 |
| `agent` | 11,054 | 105 | 23,314 | 6,037 |
| `agent-capped` | 7,475 | 100 | 20,799 | 5,743 |

- **Why the agent costs more:** each search is another rerank call, and every answer turn
  re-reads the instructions and every passage found so far.
- **Against the estimate** (`ESTIMATE.md`, after the pilot), `gpt-6-luna` input: pipeline 2.34 M
  against 2.3 M; agent 4.39 M against 3.9 M; capped 3.62 M against 3.5 M. Judge input 2.07 M
  against 2.1 M.

## What this does not show

- **One model, reasoning off.** A reasoning model might plan its searches better, or decline
  more often.
- **One kind of two-step question.** Every bridge goes through the postcode table. Other chains
  (a product to its warranty, then the warranty's terms) were not tested.
- **The judge.** It passed answers that used the model's own knowledge of postcodes as
  faithful, 5 a bridge arm. It reads the passages it is shown, not the library.
- **The S2 judge's price** doubles from 1 January 2027. E5 ran before then; a rerun after would
  cost more, or need another judge, whose scores would not compare with Season 2's.
- **The test split is small for not-found questions** (20), so the agent's lower rate of
  declining is a direction, not a finding (p 0.58).

## Run it

```bash
uv run python episodes/s5-e5-agentic-rag/build_questions.py --estimate
uv run python episodes/s5-e5-agentic-rag/run.py --split test --estimate
uv run python episodes/s5-e5-agentic-rag/analyse.py
uv run python episodes/s5-e5-agentic-rag/charts.py
uv run python episodes/s5-e5-agentic-rag/replays.py
```

`run.py` without `--estimate` makes paid calls and refuses to start without an approved budget
(`budgets.s5-e5-agentic-rag`). With the response cache from the original run it replays the
committed results with no new calls.

- **Questions:** `datasets/halvard-multi/{test,dev}.jsonl` and `build_log.json`.
- **Results:** `results/test/<arm>/` and the dev pilot in `results/dev/`.
- **Analysis:** `results/analysis.json` and `results/claims.json`.
- **Charts:** `results/charts/`: right overall, right by question type (pipeline against
  agent), searches per question, and cost.
- **Replays:** `results/replays/`: E5-BRIDGE-005 and E5-NOTFOUND-005, pipeline against agent.
