# S6 E6: Total cost of ownership

What does a system cost over three years, beyond the model? A worked sheet for Halvard's three
systems.

**Result: model calls are under 0.3% of the cost of owning any of the three.** In GBP over three
years, undiscounted:

| | Triage | Reply drafts | Warranty agent |
|---|---|---|---|
| Build | 9,000 | 24,000 | 54,000 |
| Upkeep | 21,600 | 43,200 | 86,400 |
| Model changes | 7,200 | 14,400 | 21,600 |
| Platform | 1,800 | 5,400 | 10,800 |
| Model calls | 53 | 225 | 35 |
| **Total** | **39,653** | **87,225** | **172,835** |

Upkeep is the largest line in all three. A business case that shows only API costs leaves out
almost everything.

**Decision rule:** before approving a build, ask who will look after it and for how many days a
month. That line usually outgrows the build.

**Limits**
- Every line except model calls is an invented input. The pattern holds for Halvard because the
  models are the cheapest available and the volumes are modest. Large volumes, long documents or
  dearer models can change it.
- Staff time spent on reviews is counted in E3 and E11, not here.

## Reproduce

```powershell
uv run lab economics results
```

Makes no model calls. Prices are list prices checked on 29 December 2026
([rates](../../season6/rates.yaml)); figures are in [results.json](results/results.json) and the
chart in [charts](results/charts/).
