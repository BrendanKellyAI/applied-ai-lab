# S5 E6 estimate

Written 29 November 2026, before any model call. Prices are not kept in the repo; the dollar
figures went to Brendan with the spend gate.

## Method

As E3's and E4's: each arm is E1's actual agent tokens on the same cases, times the arm's dry
run over `read`'s dry run (`lab agent estimate`, mock provider; images counted by OpenAI's
patch rule, low detail fitted in 512 by 512 pixels). The `read` arm is E1's agent and runs from
the cache at no cost.

The oracle does not ask for details the photos show, so the dry run leaves out `ask`'s extra
question. It is added by hand: one more turn a case, the size of E1's first turn without images
(about 3,300 tokens). `confirm` gets a tenth more for its extra questions.

E1's agent on these cases read 685,139 input and 12,261 output tokens on test (60 cases), and
169,341 and 3,013 on dev (14).

## Dry run

| Arm | Test dry input | Over `read` | Dev dry input | Over `read` |
|---|---|---|---|---|
| read | 2,123,117 | 1 | 497,799 | 1 |
| read-low | 1,904,385 | 0.90 | 447,045 | 0.90 |
| ask | 1,698,763 | 0.80 | 399,051 | 0.80 |
| confirm | 2,162,567 | 1.02 | 507,024 | 1.02 |

Image tokens a case: 759 at high detail, 385 at low.

## Tokens

| Arm | Dev input | Test input | Output, both |
|---|---|---|---|
| read | none (cache) | none (cache) | none |
| read-low | 0.15 M | 0.61 M | 19 k |
| ask | 0.18 M | 0.75 M | 22 k |
| confirm | 0.19 M | 0.77 M | 20 k |

In all, about 2.65 M input and 61 k output tokens on `gpt-6-luna`, about 3.9 times E1's agent
on these 60 test cases, or 0.2 times E1's whole agent run. The ceiling, every case at its input
cap, is 33 M; no E1 case came near it.
