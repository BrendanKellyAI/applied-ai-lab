# S6 E11: The AI business case

Does it pay, and which assumption would change the answer? The finance director's question, for
all three systems. The funding rule and every business input were
[committed](../../season6/case/assumptions.yaml) before any result was computed.

**Rule:** fund a system if it pays back within 18 months, its three-year net present value is
above zero, and that value stays positive in at least 80% of the checks (each input at its low,
then at its high).

**Result: fund triage and reply drafts. Do not fund the warranty agent yet; a
simpler pipeline for the same claims passes.** In GBP:

| | Triage | Reply drafts | Warranty agent |
|---|---|---|---|
| Build | 9,000 | 24,000 | 54,000 |
| Net benefit a month | 3,462 | 3,072 | 632 |
| Payback | 2.6 months | 7.8 months | 85 months |
| Net present value, three years | 101,927 | 74,429 | -33,738 |
| Checks that stay positive | 100% | 97% | 21% |
| **Decision** | **Fund** | **Fund** | **Do not fund yet** |

**Why the agent fails.** It saves the most staff time (GBP 8,457 a month), then gives half of it
back: it decides 6.4% of cases wrongly, against an assumed 4% by hand.

**The simpler system passes.** Season 5 also ran a fixed pipeline on the same 236 cases. On the
same sheet and the same rule:

| | Wrong of 236 | Net a month | Payback | Net present value | Checks positive | Passes |
|---|---|---|---|---|---|---|
| Pipeline | 9 | 3,931 | 13.7 months | 71,951 | 82% | **Yes** |
| Agent, rules in code | 15 | 632 | 85 months | -33,738 | 21% | No |
| Agent, asks before every refund | 13 | 2,294 | 23.5 months | 19,514 | 71% | No |

The pipeline settles fewer cases alone and hands more to people, but it makes fewer costly
mistakes. For warranty claims, it is the one to take forward.

**How firm is that?** Not very. The agent would have positive value at 13 wrong cases or fewer
and pass the whole rule at 11 or fewer, against the 15 measured. Its true rate could be anywhere
from 3.9% to 10.2%, which moves the value from about +118,000 to -272,000. The pipeline passes
the checks narrowly (82% against 80%), and 9 against 15 is a small difference on 236 cases. So
measure first: the error rates on more cases, and what people get wrong today.

**When to stop.** Write it with the approval: for example, stop if after three months the
measured error rate is above the rate for the same work by hand, or fewer than half of cases go
through the system.

**Decision rule:** fix the rule before the numbers, show the one assumption that would change
the answer, and treat "not yet" as a result.

**Limits**
- Halvard and its business inputs are invented; only quality and token use are measured. Use the
  method, not the figures.
- Season 5's test cases include more hard cases than a normal month would, so the agent's error
  rate is probably overstated.
- The error-rate check and the comparison with the pipeline were added after the first result.
  Neither changes the funding rule or its inputs.
- The pipeline is given the agent's build and upkeep costs. It is simpler, so that probably
  overstates its cost.

**Try it on your own numbers:** copy the assumptions file, change the values, then

```powershell
uv run lab economics case --assumptions my-assumptions.yaml
```

## Reproduce

```powershell
uv run lab economics results
```

Makes no model calls. Prices are list prices checked on 29 December 2026
([rates](../../season6/rates.yaml)); figures are in [results.json](results/results.json) and the
chart in [charts](results/charts/).
