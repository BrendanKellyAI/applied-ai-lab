# S5 E7 estimate

Written 30 November 2026, before any model call. Prices are not kept in the repo; the dollar
figures went to Brendan with the spend gate.

## Method

A dry run on the mock provider (`lab agent estimate`), with a placeholder lessons file of five
typical rules for `procedural`. Sequences run in order with each arm's memory, so pasted
transcripts and note calls are counted. The oracle takes more turns than the real agent and
adds half its path again, so its tokens are scaled by E1's real agent over the dry run:
E1's agent read 11,641 input tokens a case, and the `none` dry run here reads 25,000, a factor
of 0.46.

The oracle never calls the memory tools, so they are added by hand: one recall turn a case for
`episodic` (about 3,500 tokens, the size of E1's first turn), and one and a half turns for
`semantic` and `procedural` (recall, and a fact stored in about half the cases). The lessons
call reads the failed dev cases, about 50,000 tokens at most.

## Dry run

| Arm | Test dry input | Dev dry input | Test median a case |
|---|---|---|---|
| none | 3,206,174 | 896,402 | 25,773 |
| transcripts | 4,161,190 | 1,116,660 | 31,129 (90th percentile 41,542) |
| episodic | 3,431,613 | 959,688 | 27,588 |
| semantic | 3,576,737 | 1,000,422 | 28,756 |
| procedural | 3,676,137 | 1,028,322 | 29,556 |

## Tokens

| Arm | Dev input | Test input |
|---|---|---|
| none | 0.41 M | 1.47 M |
| transcripts | 0.51 M | 1.91 M |
| episodic | 0.57 M | 2.03 M |
| semantic | 0.65 M | 2.32 M |
| procedural | 0.66 M (the gate) | 2.36 M |
| lessons call | 0.05 M | |

In all, about 2.85 M input on dev and 10.1 M on test, about 13 M with 0.2 M output, all on
`gpt-6-luna`. E1's agent runs billed about 90% of their input at the cached rate; the budget
assumes none is cached.

## Time

Customers run in parallel, eight at a time, and each customer's cases in order: about 10
minutes for the dev pilot and gate, and 25 for the test run.
