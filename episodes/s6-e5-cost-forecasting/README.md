# S6 E5: AI cost forecasting

How far out will an estimate be? Season 5 wrote an estimate before every run and counted the
tokens after it. This compares 21 of them. No new calls.

**Result: estimates scaled from the experiment's own small pilot were close. The others were
not.**

| Estimate made from | Runs | Actual, as a multiple of the estimate | Median |
|---|---|---|---|
| A rehearsal with no model calls | 6 | 0.42 to 1.74 | 1.16 |
| An earlier, different experiment | 10 | 0.40 to 1.43 | 0.95 |
| Its own pilot | 5 | 0.95 to 1.13 | 1.02 |

Agents are hard to predict because each extra step resends the conversation. A rehearsal cannot
know how many steps the real model will take.

**A monthly budget, as a range.** The warranty agent's model bill is about GBP 0.97 a month at
Halvard's volume: 0.92 to 1.09 from its own pilot, 0.41 to 1.68 from a rehearsal.

**Decision rule:** budget from a pilot on your own work, give a range, and set a spending cap at
the provider. Without a pilot, plan for up to twice the estimate.

**Limits**
- 21 runs by one team on one model, with three estimates left out because their calls were
  replayed ([forecasts](../../season6/forecasts.yaml) says which and why).
- The own-pilot runs come from two experiments only.
- It covers tokens. Growth in use, which often moves a real bill more, is not measured here.

## Reproduce

```powershell
uv run lab economics results
```

Makes no model calls. Prices are list prices checked on 29 December 2026
([rates](../../season6/rates.yaml)); figures are in [results.json](results/results.json) and the
chart in [charts](results/charts/).
