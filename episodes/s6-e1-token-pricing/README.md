# S6 E1: Token pricing

What are you paying for when you use an AI model? One bill per system, line by line, from
calls Seasons 1 to 5 recorded. No new calls.

**Result: the bill does not follow the token count.** For the warranty agent, 81% of tokens were
cached input and made up 21% of the cost; output was under 2% of tokens and 23% of the cost.

| System | Input, share of cost | Cached input | Output | USD per 1,000 items |
|---|---|---|---|---|
| Triage, one-line prompt | 69% | 0% | 31% | 0.044 |
| Triage, full rules (91% cached) | 34% | 29% | 37% | 0.035 to 0.037 |
| Reply drafts, answers and search | 97% | 0% | 3% | 1.07 to 1.32 |
| Warranty agent, rules in code | 55% | 21% | 23% | 0.45 to 0.50 |

Shares are at the upper end of each cost; "input" includes the cache write charge.

**Reasoning.** On S1 E10's 120 tasks, the highest reasoning setting cost 3.0 times the lowest on
gpt-5.6-terra, 1.3 times on claude-sonnet-5 and 4.9 times on gemini-3.6-flash. Reasoning tokens
were 67% to 89% of the output paid for at that setting.

**Batch.** All three providers list batch work at half price, for work that can wait.

**Decision rule:** ask for the bill split into input, cached input and output before trying to
reduce it. The largest count is often not the largest cost.

**Limits**
- Some costs are ranges. OpenAI bills text it stores in its cache above the normal input rate,
  and the lab did not record that count before this season. It does now.
- Image tokens are not in the bill: S5's images were not recorded separately.

## Reproduce

```powershell
uv run lab economics results
```

Makes no model calls. Prices are list prices checked on 29 December 2026
([rates](../../season6/rates.yaml)); figures are in [results.json](results/results.json) and the
chart in [charts](results/charts/).
