# S5 E8 estimate

Written 1 December 2026, before any model call. Prices are not kept in the repo; the dollar
figures went to Brendan with the spend gate.

## Method

A dry run on the mock provider (`lab agent estimate`). The oracle walks each case's path one
tool a turn with the arm's real instructions, tools and results; truncation and compaction run
as they will for real, and each compaction call is counted (its reply is a scratchpad of a
typical length). The oracle never calls `read_reference`, so `compact-ref`'s dry run has no
section reads; at about 150 tokens a section and a few reads a case they add little. Every case
gets extra turns (half its path again), each the size of its last request.

The oracle takes more turns than the real agent, which asks for several tools in one turn. As
in E7, the dry run is scaled by E1's real agent over its dry run, a factor of 0.46. The pilot
checks this: if it reads more than 1.3 times its estimate, a new estimate goes to Brendan
before the test run.

## Dry run

| Arm | Dev dry input | Test dry input | Test median a case |
|---|---|---|---|
| full | 1,375,838 | 4,724,056 | 178,503 |
| truncate | 1,201,546 | 3,912,955 | 133,041 |
| compact | 1,082,054 | 3,571,898 | 130,450 |
| compact-ref | 926,054 | 3,064,298 | 112,450 |

In the dry run, `compact` reads 0.76 of `full`'s tokens and `compact-ref` 0.86 of `compact`'s.

## Tokens

| | Dev input | Test input |
|---|---|---|
| Dry run | 4.59 M | 15.27 M |
| Scaled (0.46) | 2.1 M | 7.0 M |

In all, about 9.1 M input and 0.2 M output on `gpt-6-luna`. The budget assumes no input is
cached. If the real agent took as many turns as the oracle (no scaling), the total would be
about 20 M input.

## Time

Eight cases at a time: about 10 minutes for the dev pilot and 25 for the test run.
