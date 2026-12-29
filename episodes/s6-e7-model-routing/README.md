# S6 E7: Model routing

How much could a router gain, at most? Season 3 asked eight models the same 520 questions, so any
routing rule can be replayed over the recorded answers. No new calls.

**Result: even a perfect router would gain 12 to 14 answers in 520.** The cheap model
(gpt-6-luna) alone handled 461 right.

| Dearer model | Dear model only | Ask again when the cheap one declines | Perfect router |
|---|---|---|---|
| gpt-6.1-sol | 462 (21x) | 460 (6.7x) | 473 (1.6x) |
| claude-sonnet-5-5 | 465 (30x to 37x) | 463 (9.5x to 11x) | 475 (2.0x to 2.2x) |
| claude-opus-5-5 | 461 (69x to 84x) | 460 (20x to 25x) | 474 (3.0x to 3.5x) |

Answers handled right, and the cost of the answer calls as a multiple of the cheap model's.

A perfect router knows which answers are wrong before it asks, so no real one can match it. The
rule a real system could use, asking again when the cheap model says it cannot answer, moved the
total by 2 at most: 107 of the 120 questions with no answer in the library were rightly declined
the first time.

**Decision rule:** work out the most a router could gain before building one. If the best
possible gain is small, spend the time elsewhere.

**Limits**
- One task, where the models scored close together. Where the dearer model is far better, a
  router has more to gain. Run this check on your own work.
- Google's models were scored by a different judge, so they are left out.

## Reproduce

```powershell
uv run lab economics results
```

Makes no model calls. Prices are list prices checked on 29 December 2026
([rates](../../season6/rates.yaml)); figures are in [results.json](results/results.json) and the
chart in [charts](results/charts/).
