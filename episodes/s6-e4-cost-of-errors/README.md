# S6 E4: The cost of errors and human review

When is the more expensive system the cheaper one? The same 236 cases as E3, with the cost of one
wrong outcome changed from nothing to GBP 150. No new calls.

**Result: which system is cheaper depends on what a mistake costs.** The pipeline asks people
more often and errs less (9 wrong of 236, against 26 for the agent and 15 with rules in code).

| Cost of one wrong outcome (GBP) | Pipeline | Agent | Agent, rules in code |
|---|---|---|---|
| 0 | 1.83 | **0.57** | 0.59 |
| 15 | 2.40 | 2.22 | **1.55** |
| 30 | 2.98 | 3.87 | **2.50** |
| 75 | **4.69** | 8.83 | 5.36 |
| 150 | **7.55** | 17.09 | 10.13 |

GBP a case. The pipeline becomes cheaper than the plain agent above about GBP 18 a mistake, and
cheaper than the agent with rules in code above about GBP 49.

**Asking people.** Asking before every refund cost GBP 4.70 a case, asking by the policy 5.36 and
never asking 6.22. Never asking saved nothing: more cases went to a person in the end. The first
two differ mainly by two wrong cases (13 and 15), too few to call one better.

**Decision rule:** estimate what one mistake costs before comparing systems. Then find the cost
at which the answer changes, and ask which side of it you are on.

**Limits:** staff time is invented; one run per arm; every mistake is given the same cost.

## Reproduce

```powershell
uv run lab economics results
```

Makes no model calls. Prices are list prices checked on 29 December 2026
([rates](../../season6/rates.yaml)); figures are in [results.json](results/results.json) and the
chart in [charts](results/charts/).
