# S6 E2 estimate

Written 29 December 2026, before any model call. From `uv run lab economics cache-gap`.

| | |
|---|---|
| Calls | 320 (160 pairs) |
| Input tokens | about 380,000 |
| Output tokens | at most 64,000; Season 4's answers averaged about 27 each, so about 9,000 |
| Cost at most | USD 0.08, if nothing is read from the cache and every answer runs to its limit |
| Time | about 37 minutes, set by the 35-minute gap |

The time cannot be cut without dropping the 35-minute gap, the only one past the documented
minimum. Without it the run takes about 27 minutes.

The runner refuses to start until `budgets.s6-e2-prompt-caching` is set in the local prices file.
It saves each call as it returns.

**Rehearsed** with no spend, on a stand-in whose cache lasts exactly 30 minutes: 160 pairs
complete, all read from the cache at 1, 10 and 25 minutes, none at 35.
