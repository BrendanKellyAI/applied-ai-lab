# S5 E14 estimate

Written 3 December 2026, before any model call. Prices are not kept in the repo.

## Method

Both arms send E9's `harness-cover` requests, if MCP changes nothing. E9 ran that arm on the 58
dev and 236 test cases, so every request should be in the cache: no new tokens.

## Tokens

| | Case runs | New input, expected | If nothing hit the cache |
|---|---|---|---|
| Dev, 2 arms | 116 | 0 | 1.4 M (`mcp` only) |
| Test, 2 arms | 472 | 0 | 2.8 M (`mcp` only) |

`harness-cover` read 11,877 input tokens a test case. The budget covers the case where nothing
hits: 4.2 M input, about 0.05 M output. If the pilot reads any new tokens, the requests that
missed are found and reported before the test run.

## Time

From the cache: about a minute for the pilot and three for the test run, mostly MCP sessions
opened in process.
