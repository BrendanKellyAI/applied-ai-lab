# S6 E8: Self-hosting an open model

At what volume does your own GPU cost less than an API? Season 4 measured the tuned 0.6B model at
247 seconds per 1,000 messages on a T4 GPU. No new calls or GPU jobs.

**Result: Halvard would need about 183 times its volume for an always-on GPU to break even.**

| At 20,250 messages a month | USD a month |
|---|---|
| API, 947-token prompt | 2.20 |
| API, 1,193-token prompt, mostly cached | 0.75 |
| GPU rented only while it works | 0.77 |
| GPU always on | 401.50 |

Against the first prompt, break-even is about 3.7 million messages a month. Against the cached
one there is none: one machine would run out of capacity (10.6 million a month) first.

Renting by the hour looks as cheap as the API, but it means answering in batches, and the figure
leaves out starting the machine. One day of upkeep, GBP 600, is more than twenty years of the API
bill at this volume.

**Decision rule:** compare an always-on machine with your real monthly API bill. If the bill is
less than the rent, host your own only for another reason: data that may not leave, no
connection, or hardware you already own.

**Limits**
- The GPU price (USD 0.35 an hour) is a list price; the machine around it (USD 0.20) is assumed.
- The API figures use one cheap model. Against a dearer model, break-even comes much sooner.
- Batch speed on one T4. Answering live, one message at a time, is slower.

## Reproduce

```powershell
uv run lab economics results
```

Makes no model calls. Prices are list prices checked on 29 December 2026
([rates](../../season6/rates.yaml)); figures are in [results.json](results/results.json) and the
chart in [charts](results/charts/).
