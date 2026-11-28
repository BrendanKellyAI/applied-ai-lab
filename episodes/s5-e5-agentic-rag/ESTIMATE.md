# S5 E5 estimate

Written 28 November 2026, before any model call. Prices are not kept in the repo; the dollar
figures went to Brendan with the spend gate.

## Method

- **Questions** (`build_questions.py --estimate`): 161 wording tasks of about 90 tokens each,
  up to four passes, on `gemini-3.1-flash-lite`; up to 161 label checks of about 150 tokens on
  `claude-haiku-5-5`.
- **Agent arms** (`run.py --estimate`): an oracle on the mock provider searches once for each
  fact a question needs (two for multi-part and not-found questions, one for single), with the
  keyword search standing in for the reference retrieval, then gives the reference answer.
  Tokens are counted from the real requests. Each search also costs one rerank call, counted
  at S5 E1's measured 5,900 input tokens.
- **Pipeline arm:** one rerank and one answer a question, counted from the real prompt.
- **Judge:** the S2 judge's instructions, the question, the reference answer and every passage
  the arm was given, counted with the arm's passages; 300 output tokens a verdict.
- Before the questions are written, each question's fact sentences stand in for its wording.

## Tokens

| Run | Arm | gpt-6-luna input | gpt-6-luna output | Judge input | Judge output |
|---|---|---|---|---|---|
| Dev, 31 | pipeline | 0.31 M | 5 k | 0.13 M | 9 k |
| Dev, 31 | agent | 0.68 M | 13 k | 0.13 M | 9 k |
| Dev, 31 | agent-capped | 0.68 M | 13 k | 0.13 M | 9 k |
| Test, 130 | pipeline | 1.30 M | 22 k | 0.57 M | 39 k |
| Test, 130 | agent | 2.67 M | 50 k | 0.57 M | 39 k |
| Test, 130 | agent-capped | 2.67 M | 50 k | 0.57 M | 39 k |

Questions: about 60 k generator and 24 k checker input tokens.

- **The judge is most of the cost:** it reads every passage an arm was given, and it is the
  dearest model in the episode.
- **The real agent may search more than the oracle,** up to 8 times; each extra search adds
  five passages to its answer turns and to what the judge reads. The budget line carries
  headroom for that, and the dev pilot measures it before the test run.

## After the dev pilot, 28 November 2026

The pilot (30 questions after the label check) read more than the dry run predicted:

| Arm | gpt-6-luna input, estimated | Actual | Judge input, estimated | Actual |
|---|---|---|---|---|
| pipeline | 0.31 M | 0.54 M | 0.13 M | 0.13 M |
| agent | 0.68 M | 1.00 M | 0.13 M | 0.18 M |
| agent-capped | 0.68 M | 0.89 M | 0.13 M | 0.18 M |

Each rerank call read about 13,900 tokens, not the 5,900 measured in E1, and the agent searched
1.7 times a question. The judge wrote about 50 tokens a verdict, not 300. Scaled from the
pilot, the test run (128 questions) reads about 2.3 M (pipeline), 3.9 M (agent) and 3.5 M
(agent-capped) gpt-6-luna input tokens and about 2.1 M judge input tokens: about 1.07 times the
first estimate in money, but over 1.3 times in tokens for the agent, so it went back to Brendan
before the test run.
