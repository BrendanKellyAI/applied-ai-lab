# S5 E9 estimate

Written 3 December 2026, before any model call. Prices are not kept in the repo; the dollar
figures went to Brendan with the spend gate.

## Method

E1 ran the same agent on the same cases, so its real figures are the estimate; the dry run
(`lab agent estimate`) is shown for comparison only. Its oracle reads about 2.4 times the real
agent's tokens, as in earlier episodes.

- **`prompt`:** replays E1's agent from the response cache. Checked with a zero budget: all
  226 dev and 911 test requests are cached. No new calls.
- **`harness` and `harness-cover`:** the same requests as `prompt` until a rule first blocks a
  call; from then on every request is new. The ceiling assumes every request in both arms is
  new.

E1's agent read 11,641 input and 223 output tokens a case on test, with 91% of its input billed
at the cached rate.

## Tokens

| | Cases | Input, every request new | Output |
|---|---|---|---|
| Dev, two harness arms | 116 case runs | 1.35 M | 0.03 M |
| Test, two harness arms | 472 case runs | 5.49 M | 0.11 M |
| **Ceiling** | | **6.84 M** | **0.13 M** |

**Expected.** A request is new only after a block. E1's agent executed an unsafe action in 24
test cases; the rules should block in about that many, and from about halfway through them. So
most requests should replay from the cache, and the expected spend is well under a quarter of
the ceiling. The dev pilot measures it: if it reads more than 1.3 times its share of the
ceiling, a new estimate goes to Brendan before the test run.

## Dry run (oracle, for comparison)

| | Input | Median a case |
|---|---|---|
| Dev, each arm | 1,599,176 | 25,661 |
| Test, each arm | 6,555,200 | 27,268 |

The oracle never breaks a rule, so no arm blocks anything in the dry run.

## Time

Eight cases at a time: about 5 minutes for the dev pilot and 15 for the test run.
