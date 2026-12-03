# S5 E13 estimate

Written 3 December 2026, before any model call. Prices are not kept in the repo.

## Method

From E9's real run: `harness-cover`, which `single` is, read 11,877 input tokens a test case in
3.9 turns. A team adds triage's turns and a handoff, and each agent's instructions carry the
full policy. Allow 20,000 a case in each team arm. `single` replays E9 from the cache.

## Tokens

| | Case runs | Input |
|---|---|---|
| Dev, 2 team arms | 116 | 2.3 M |
| Test, 2 team arms | 472 | 9.4 M |
| **Total** | 588 | **11.8 M** |

- **Output:** about 0.15 M.
- **Ceiling:** every team case at its 150,000 token cap, 88 M input. The cap stops a case there.
- **Caching:** each agent's instructions are the same across cases, so they cache as the single
  agent's do.

The dev pilot measures the real figure: if it reads more than 1.3 times its share (2.3 M, so
above 3.0 M), the estimate is redone before the test run.

## Time

Twelve cases at a time, 240 requests a minute. About 5 minutes for the pilot and 15 for the
test run.
