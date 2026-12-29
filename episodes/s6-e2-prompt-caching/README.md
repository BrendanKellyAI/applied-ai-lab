# S6 E2: Prompt caching

When does repeated text get cheaper, and does the saving survive real traffic?

**Result: the saving lasted 25 minutes and was gone at 35. The claim held.** Forty prompts at each
gap, each sent once and sent again after the wait with a different customer message:

| Wait before the repeat | Read from the cache | 95% interval | Cost of the repeat, against the first |
|---|---|---|---|
| 1 minute | 40 of 40 | 91% to 100% | 0.22x |
| 10 minutes | 40 of 40 | 91% to 100% | 0.23x |
| 25 minutes | 40 of 40 | 91% to 100% | 0.23x |
| 35 minutes | 0 of 40 | 0% to 9% | 1.00x |

OpenAI documents a life of at least 30 minutes. In this run it behaved like a limit, not only a
minimum. The run was valid by the rules in [the pre-registration](PREREGISTRATION.md): every pair
completed on time, and no first prompt was already in the cache.

## Long prompts can cost less than short ones

Season 4's triage prompts, 600 messages each, sent back to back:

| Prompt | Tokens a message | Read from the cache | Cost against the 947-token prompt |
|---|---|---|---|
| One line | 308 | 0% | 0.41x |
| Definitions | 947 | 0% | 1.00x |
| Full rules | 1,193 | 91% | **0.33x** |
| 8 examples | 1,512 | 93% | 0.36x |
| 32 examples | 4,654 | 98% | 0.66x |

OpenAI caches only prompts of 1,024 tokens or more, so the 947-token prompt paid full price every
time.

## What it means for a real desk

- **Busy enough:** Halvard's 20,250 messages a month are one every two minutes or so on average.
  The rules stay in the cache through the working day.
- **Too quiet:** when messages come more than 30 minutes apart, every one pays full price, plus
  the charge for storing text (1.25 times the input rate) that nobody reads back. The input
  then costs up to a quarter more than if there were no cache.

**Decision rule:** put the text that never changes first, get it past the provider's minimum
length, and check how far apart your calls are. Under 30 minutes, count on the saving. Over it,
do not put it in the budget.

**Limits**
- One model, one provider, one prompt of about 1,100 shared tokens, one afternoon. The 40 pairs at
  each gap ran at about the same time, so the intervals do not cover other days.
- Each prompt was repeated once. Whether each reuse restarts the 30 minutes was not tested.
- Nothing was tested between 25 and 35 minutes.

## Against the estimate

320 calls, USD 0.037 against a ceiling of 0.08, in 35 minutes against an estimate of 37
([estimate](ESTIMATE.md)).

## Reproduce

```powershell
uv run lab economics results
```

```powershell
uv run lab economics cache-gap --dry-run
```

Neither makes a model call. Every call's counts are in [results/run](results/run/), the figures in
[results.json](results/results.json) and the charts in [charts](results/charts/). Prices are list
prices checked on 29 December 2026 ([rates](../../season6/rates.yaml)).
