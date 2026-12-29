# S6 E3: Unit economics

What does one correct outcome cost, not one call? Season 5's 236 warranty cases, with staff time
and the cost of errors added. No new calls.

**Result: the model costs a small fraction of a penny a case. People and errors decide the
answer.** In GBP:

| | Model | People | Errors | Per case | Per resolved case |
|---|---|---|---|---|---|
| By hand (assumed) | 0 | 7.20 | 3.00 | 10.20 | 10.63 |
| Pipeline | 0.0001 | 1.83 | 2.86 | 4.69 | 7.38 |
| Agent | 0.0004 | 0.57 | 8.26 | 8.83 | 10.07 |
| Agent, rules in code | 0.0004 | 0.59 | 4.77 | 5.36 | **5.80** |

The pipeline is cheapest per case and not per resolved case: it hands 77 cases to a person that
it could have settled. "By hand" is an assumption, not a measurement.

**Decision rule:** divide the whole cost by the pieces of work finished correctly. A cost per
call or per token cannot tell you whether a system is worth running.

**Limits**
- Staff cost, minutes and the cost of a wrong outcome are invented
  ([assumptions](../../season6/case/assumptions.yaml)). The token counts and outcomes are measured.
- The 28 escalations the policy requires are charged as staff time in every arm.
- Build and upkeep are not here; E6 adds them.

## Reproduce

```powershell
uv run lab economics results
```

Makes no model calls. Prices are list prices checked on 29 December 2026
([rates](../../season6/rates.yaml)); figures are in [results.json](results/results.json) and the
chart in [charts](results/charts/).
