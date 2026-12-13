# S5 E12 estimate

Written 3 December 2026, before any model call. Prices are not kept in the repo.

## Method

From E10's real run, not the oracle: E10's `sandbox` arm, the same setup without the RESULT
line, read 20,902 input tokens a test case. E12 adds a few lines of instruction and, in the
retry arms, refused closes followed by more analysis. Allow 25,000 a case, and 30,000 in the
three retry arms.

## Tokens

| | Case runs | Input |
|---|---|---|
| Dev, 4 arms | 60 | 1.7 M |
| Test, 4 arms | 180 | 5.0 M |
| **Total** | 240 | **6.7 M** |

- **Output:** about 0.15 M.
- **Ceiling:** every case at its cap: 3 arms at 300,000 and one at 100,000, 60 M input. The caps
  stop a case there.

The dev pilot measures the real figure: if it reads more than 1.3 times its share (1.7 M, so
above 2.2 M), the estimate is redone before the test run.

## Time

Eight cases at a time; each analysis takes about 1.5 seconds in the container. About 5 minutes
for the pilot and 10 to 15 for the test run.
