# S6 E10: AI vendor pricing

Per token, per seat or per outcome: which one puts the risk on whom? A teaching episode, with
Halvard's own cost as the yardstick. No vendor is named or ranked.

| You pay | More use than planned | Long or hard cases | Wrong answers |
|---|---|---|---|
| Per token | You pay more | You pay more | You pay for them |
| Per seat | The vendor carries it, up to a fair use limit | The vendor carries it | You pay for them |
| Per outcome | You pay more, for work done | The vendor carries it | The vendor, if "outcome" is defined well |

**What a fair price looks like.** The cost of building and running each system for three years,
divided by the work it does, in GBP:

| System | Per task | Per finished task | Of which model calls, per task |
|---|---|---|---|
| Triage | 0.06 | 0.06 | 0.0001 |
| Reply drafts | 0.39 | 0.43 | 0.0010 |
| Warranty agent | 1.88 | 2.03 | 0.0004 |

A vendor charging less than this is cheaper than building, if the quality is the same. A price
far above the model cost is not a sign of a bad deal: most of the cost was never the model.

**Before signing a price per outcome, ask:** who decides that a case is resolved? Is a case that
comes back next week charged again? Is a case passed to a person charged? What is the minimum
spend?

**Decision rule:** choose the pricing that puts each risk on whoever can control it, and compare
every quote with your own cost per finished task.

**Limits:** build, upkeep and volumes are invented. Seat prices are described, not measured. Staff
time and the cost of errors apply to both sides and are not in the table.

## Reproduce

```powershell
uv run lab economics results
```

Makes no model calls. Prices are list prices checked on 29 December 2026
([rates](../../season6/rates.yaml)); figures are in [results.json](results/results.json) and the
chart in [charts](results/charts/).
