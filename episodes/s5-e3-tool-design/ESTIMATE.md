# S5 E3 estimate

Written 28 November 2026, before any model call. Prices are not kept in the repo; the dollar
figures went to Brendan with the spend gate.

## Method

`lab agent estimate` dry runs each arm with the mock oracle, which takes each case's correct
path. E1's real agent read 0.42 of the input tokens and wrote 0.23 of the output tokens its dry
run predicted, so each arm is estimated as E1's actual tokens times the arm's dry run over the
reference's. The `clear` arm is E1's agent: its requests are in the cache, so it costs nothing.
`raised` is costed as if no run ends early, so it is an upper bound.

## Tokens

| Arm | Run | Cases | Dry input | Estimated input | Estimated output |
|---|---|---|---|---|---|
| terse | dev | 58 | 1,385,311 | 0.58 M | 13 k |
| terse | test | 236 | 5,684,122 | 2.38 M | 53 k |
| strict | dev | 58 | 1,628,068 | 0.68 M | 13 k |
| strict | test | 236 | 6,672,876 | 2.80 M | 53 k |
| raised | dev | 58 | 1,599,176 | 0.67 M | 13 k |
| raised | test | 236 | 6,555,200 | 2.75 M | 53 k |
| clear | both | | | none (cache) | none |

In all, about 9.9 M input and 200 k output tokens, about 1.3 times E1's agent run on test. E1
billed about 91% of its agent's input at the cached rate; the same is expected here.
