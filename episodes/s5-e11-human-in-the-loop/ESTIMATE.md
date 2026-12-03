# S5 E11 estimate

Written 3 December 2026, before any model call. Prices are not kept in the repo; the dollar
figures went to Brendan with the spend gate.

## Method

Two sources. The oracle's dry run (`lab agent run --dry-run` on the mock provider) counts every
request as it would be sent, with each arm's real instructions, tools and tool results. E9's
`harness-cover` arm is the real agent with the same settings as `ask-by-policy`: on the test
cases it read 2.80 M input tokens against the oracle's 2.00 M, so the real agent reads about 1.4
times the oracle here. The estimate is the oracle's figure times 1.4.

`ask-by-policy` costs nothing new: its requests are E9's `harness-cover`, served from the cache
(checked on the 58 dev cases before writing this: 0 new calls, every end state the same).

## Tokens

| | Cases | Oracle input | Estimate input | Estimate output |
|---|---|---|---|---|
| Dev, `ask-every` | 58 | 0.49 M | 0.69 M | 0.014 M |
| Dev, `never-ask` | 58 | 0.46 M | 0.64 M | 0.013 M |
| Test, `ask-every` | 236 | 2.04 M | 2.85 M | 0.055 M |
| Test, `never-ask` | 236 | 1.88 M | 2.64 M | 0.051 M |
| `ask-by-policy`, both | 294 | | 0 (cache) | 0 |
| **Total** | | 4.87 M | **6.82 M** | **0.13 M** |

Dev rows are the dev dry run's total (1.44 M over the three arms) split by the test run's
proportions.

- **Most input bills at the cached rate:** 90.5% of E9's `harness-cover` input did.
- **Search:** the knowledge base's rerank calls are extra, about 45 a test run in E9.
- **Ceiling:** every case at its 150,000 token cap, 88 M input. The caps stop a case there.

The dev pilot measures the real figure: if it reads more than 1.3 times its share (1.34 M, so
above 1.74 M), a new estimate goes to Brendan before the test run.

## Time

Eight cases at a time. E9's test arms took a few minutes each; a pause writes and reads back
under a megabyte (the case database is about 450 KB). About 5 minutes for the pilot and 10 for
the test run.
