# S6 E9: Switching costs

What does it cost to change model or provider, and what does it cost to stay? Uses Season 3 E9's
three recorded switches on the 520 library questions. No new calls.

**Result: at Halvard's volume the price of tokens is no reason to switch in either direction.**
One switch is assumed to take 4 days, GBP 2,400. The whole model bill is GBP 6.25 a month.

| Model | Handled right, of 520 | Model bill | GBP a month |
|---|---|---|---|
| gpt-6-luna (today) | 461 | 1.0x | 6.25 |
| gpt-5.6-luna (previous version) | 461 | 1.3x | 7.96 |
| claude-haiku-5-5 | 456 | 1.2x | 7.22 |
| gemini-3.5-flash-lite | 436 | 1.4x | 8.95 |

None of the three is cheaper than today's model. For a firm already on one of them, moving to
today's would pay back within a year only above roughly 470,000 to 1.3 million contacts a month.
Halvard has 6,300.

These multiples are smaller than Season 3's 1.8 to 3.4 because they include the search step,
which uses the same model in every arm, and use December's prices.

**Staying has a price too.** Google lists gemini-3.6-flash and gemini-3.8-flash at twice the
price from 1 January 2027. Models are also retired, which makes a switch a matter of when.

**Decision rule:** keep a test set ready so a forced switch takes days. Move for quality, risk or
retirement; for price, only when the yearly saving is larger than the work.

**Limits**
- The days per switch are invented. Changing the embedding model also means re-embedding the
  library (S2 E12), which is not priced here.
- The Google arm was scored by a different judge, so its total is less certain.

## Reproduce

```powershell
uv run lab economics results
```

Makes no model calls. Prices are list prices checked on 29 December 2026
([rates](../../season6/rates.yaml)); figures are in [results.json](results/results.json) and the
chart in [charts](results/charts/).
