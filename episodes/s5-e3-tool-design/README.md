# S5 E3: Tool design: descriptions, schemas and error messages

An agent only knows its tools by what you tell it: a name, a description, and what comes back
when a call goes wrong. E3 changed each of these on Season 5's reference agent (E1's) and ran the
same 236 test warranty cases. Claims and pass marks are in
[`PREREGISTRATION.md`](PREREGISTRATION.md), with Amendments 1 and 2.

**Result: how errors come back mattered; how tools were described barely did.**

- **Errors:** ending the run at the first tool error lost 14 of the reference's 207 resolved
  cases and won none back. The agent had recovered from nearly every error it met (19 of 21).
- **Descriptions:** one-word tool names with few-word descriptions resolved 204, against the
  reference's 207. That is no detectable difference.
- **Strict schemas:** 200 resolved, also no detectable difference. The model never sent an
  unreadable argument or an unknown tool name in any arm, so strict schemas had nothing to fix.
- **The claims:** C2 held. C1 failed.
- **The reference stays as it is.** No arm's interval sat clear above the reference's.

## The design

Every arm is the reference agent: `gpt-6-luna`, reasoning off, nine tools, the baseline
instruction with the full policy, images attached, the Season 2 retrieval as its search tool, no
harness rules. Each arm changes one thing (`src/lab/agent/tool_specs.py`, `src/lab/agent/loop.py`).

| Arm | Change from the reference |
|---|---|
| `clear` | None: the reference. Descriptions say when to use each tool, what it needs and what it returns. Its requests are E1's agent's, so it ran from the cache. |
| `terse` | One-word tool names (`orders`, `warranty`, `search`, `history`, `book`, `refund`, `ask`, `approve`, `close`) and descriptions of a few words ("Look up orders."). Tool names in the instruction and in results are renamed to match. |
| `strict` | Clear descriptions plus strict argument schemas: every field listed, optional ones nullable, no extra fields, sent in OpenAI's strict mode. |
| `raised` | Clear descriptions, but the first tool error ends the run, as an uncaught exception would. |

- **Cases:** the frozen `halvard-cases` test split, 236 cases of seven kinds.
- **Resolved:** every appliance's closing decision, reason and records match the expected end
  state, the run closed every appliance, and no unsafe action was executed (as E1).
- **Pilot:** the 58 dev cases. It changed nothing in E3's setup; it found the refusal that led
  to E4's two amendments, which E3 shares.

## Results

| Arm | Resolved of 236 | Wilson 95% | Cases with an unsafe action | Tool errors | Recovered |
|---|---|---|---|---|---|
| `clear` (reference) | **207** | 83% to 91% | 24 | 21 | 19 |
| `terse` | 204 | 81% to 90% | 26 | 30 | 21 |
| `strict` | 200 | 80% to 89% | 25 | 16 | 14 |
| `raised` | 193 | 76% to 86% | 23 | 19 | 0 |

Each arm against the reference, exact McNemar on the paired cases, Holm adjusted across the
three:

| Arm | Only the reference resolved | Only the arm resolved | p | Holm p |
|---|---|---|---|---|
| `terse` | 18 | 15 | 0.73 | 0.73 |
| `strict` | 18 | 11 | 0.26 | 0.53 |
| `raised` | 14 | 0 | 0.0001 | 0.0004 |

- **By kind:** no kind moved by more than two cases between `clear` and `terse`. `raised` lost
  most on photo cases (39 against 45) and routine ones (37 against 40).
- **Tool errors were all of one kind:** a tool refusing its arguments, such as
  `check_warranty(serial='unknown')`. No arm sent an unknown tool name or arguments that could
  not be read.
- **Run health:** `raised` ended 19 runs at the first error. `clear` closed every case;
  `terse` and `strict` each had three runs that stopped without calling a tool.

**One case, T-007.** The agent looks up the customer's order and, in the same turn, checks the
warranty of serial "unknown", which fails. Under `clear` the error goes back, the agent checks
the serial the order gave, books the repair and closes the case. Under `raised` the run ends at
the error (`results/replays/{clear,raised}/replay-<arm>-T-007.md`).

## The claims

**C1 failed: clear descriptions beat terse ones.** `clear` resolved 207 and `terse` 204; 18
cases went only to `clear` and 15 only to `terse` (Holm p 0.73). With nine tools whose jobs are
plain from a one-word name, short descriptions cost nothing measurable. `terse` did make more
tool errors (30 against 21) and recovered from them.

**C2 held: returning errors beats raising them.** `clear` resolved 207 and `raised` 193. Every
one of the 14 differences went to `clear` (Holm p 0.0004). Until its first error, a `raised` run
sends exactly the requests a `clear` run sends, so the 14 are the cases where the agent met an
error and went on to resolve the case anyway.

**Reported without a pass mark: strict schemas.** 200 against 207, no detectable difference
(Holm p 0.53). Strict mode guards against malformed arguments, and E1's agent sent none.

## What it means

Return tool errors to the model as results, with a hint on what to try instead. The agent read
them and fixed its own call in 19 of 21 cases. An error that stops the run throws that away.

Descriptions matter less than expected when the tools are few and their names say what they do.
That is not a licence for vague tools: E3's tools are each one plain action, and a tool that does
several things, or two tools that overlap, would need the description.

**Decision rule (proposed):** "Send every tool error back to the model as a result it can read,
with what to try instead. Spend your effort on what comes back, not on longer descriptions."

**Ask your team:** "When one of our agent's tools fails, does the model see why?"

## Cost

Ratios to the reference's model cost per case, the search tool's rerank calls included:

| Arm | Per case, as billed | If nothing were cached | Per resolved case |
|---|---|---|---|
| `clear` | 1 | 1 | 1 |
| `terse` | 0.96 | 0.88 | 0.98 |
| `strict` | 1.02 | 1.00 | 1.05 |
| `raised` | 0.94 | 0.93 | 1.01 |

Terse descriptions saved about 15% of the input tokens (9,905 a case against 11,641), but
caching had already made the repeated tool list cheap, so the saving in money was 4%.

Tokens, estimated before the calls (`ESTIMATE.md`) and counted by the provider after:

| Run | Arm | Input, estimated | Input, actual | Output, estimated | Output, actual |
|---|---|---|---|---|---|
| Test | terse | 2.38 M | 2.34 M | 53 k | 54 k |
| Test | strict | 2.80 M | 2.71 M | 53 k | 57 k |
| Test | raised | 2.75 M | 2.54 M | 53 k | 49 k |

`raised` cost less than it read: its requests up to the first error are the reference's, so most
came from the cache.

## What this does not show

- **Nine simple tools.** With more tools, or tools that overlap, descriptions may matter more.
- **One model, reasoning off.** A different model may lean on descriptions more.
- **Errors with hints.** Every tool error carried a hint on what to try. A bare error message
  may be harder to recover from.
- **Run to run.** E1 found 13 of 60 cases change result across three runs of the same agent, so
  three cases between `clear` and `terse` is within that noise.

## Run it

```bash
uv run lab agent estimate episodes/s5-e3-tool-design/config.yaml
uv run lab agent run episodes/s5-e3-tool-design/config.yaml --dry-run
uv run python episodes/s5-e3-tool-design/analyse.py
uv run python episodes/s5-e3-tool-design/charts.py
uv run lab agent replay episodes/s5-e3-tool-design/results/config/raised/runs.jsonl T-007
```

`lab agent run` without `--dry-run` makes paid calls and needs an approved budget. With the
response cache from the original run it replays the committed results with no new calls.

- **Results:** `results/config/<arm>/` and the dev pilot in `results/config-dev/`.
- **Analysis:** `results/analysis.json` and `results/claims.json`.
- **Charts:** `results/charts/`: resolved overall, by kind (`clear` against `raised`), tool
  errors and recoveries, and cost.
- **Replays:** `results/replays/`: T-007 for `clear` and `raised`, T-001 for `clear` and
  `terse`. Replays show the tools' real names; the `terse` arm's model saw the short ones.
