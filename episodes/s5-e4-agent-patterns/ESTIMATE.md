# S5 E4 estimate

Written 28 November 2026, before any model call. Prices are not kept in the repo; the dollar
figures went to Brendan with the spend gate.

## Method

As E3's (`../s5-e3-tool-design/ESTIMATE.md`): each arm is E1's actual agent tokens times the
arm's dry run over the reference's. The mock oracle answers plan and check calls with fixed text
of a typical length. The `react` arm is E1's agent and runs from the cache at no cost.

## Tokens

| Arm | Run | Cases | Dry calls | Dry input | Estimated input | Estimated output |
|---|---|---|---|---|---|---|
| plan-execute | dev | 58 | 559 | 1,849,256 | 0.78 M | 15 k |
| plan-execute | test | 236 | 2,288 | 7,615,600 | 3.19 M | 63 k |
| reflect | dev | 58 | 614 | 1,615,812 | 0.68 M | 17 k |
| reflect | test | 236 | 2,505 | 6,649,665 | 2.79 M | 69 k |
| react | both | | | | none (cache) | none |

In all, about 7.4 M input and 164 k output tokens, about 1.0 times E1's agent run on test. The
real agent may object to more checks or re-plan more than the oracle does; the budget line
carries headroom for that.
