# S5 E10 estimate

Written 3 December 2026, before any model call. Prices are not kept in the repo; the dollar
figures went to Brendan with the spend gate.

## Method

No agent has run on the telemetry cases before, so there are no real figures: the estimate is
the oracle's dry run (`lab agent estimate`), which counts every request as it would be sent,
with the arm's real instructions, tools and tool results. In the `sandbox` arm the oracle's
analysis gets a fixed, typical output from a stub (nothing runs). In earlier Season 5 episodes
the oracle read about 2.4 times the real agent's tokens, so the dry run is treated as a high
estimate, not the expected spend.

## Tokens (oracle)

| | Case runs | Input | Output | Median input a case |
|---|---|---|---|---|
| Dev, `read` | 15 | 1.59 M | 0.013 M | 96,309 |
| Dev, `sandbox` | 15 | 0.51 M | 0.015 M | 35,699 |
| Test, `read` | 45 | 4.47 M | 0.038 M | 97,178 |
| Test, `sandbox` | 45 | 1.55 M | 0.046 M | 35,521 |
| **Total** | 120 | **8.12 M** | **0.11 M** | |

- **The `read` arm costs about three times `sandbox`:** the pasted log (up to about 18,000
  tokens) is sent again on every turn. Most of it should bill at the cached rate, as it sits in
  the first message.
- **Expected:** about 3.4 M input tokens (the oracle's figure over 2.4), within the handover's
  3 to 5 M.
- **Ceiling:** every case at its 300,000 token cap, 36 M input. The caps stop a case there.

The dev pilot measures the real figure: if it reads more than 1.3 times its share of the
oracle's total (2.10 M of 8.12 M), a new estimate goes to Brendan before the test run.

## Time

Eight cases at a time. A container starts, runs and is removed in about 1.5 seconds; the trial
analyses took under 2 seconds each. About 5 minutes for the dev pilot and 10 to 15 for the test
run, plus the containment suite (about a minute, two scripts waiting out the 20 second limit).
