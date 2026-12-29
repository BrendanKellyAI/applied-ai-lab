# S6 E2: Prompt caching

When does repeated text get cheaper, and does the saving survive real traffic?

**Status: the run is built and rehearsed, and waits for approval.** See
[the pre-registration](PREREGISTRATION.md) and [the estimate](ESTIMATE.md). No model call has been
made for this episode.

## What Season 4's calls already show

Six hundred triage messages per prompt, sent back to back:

| Prompt | Tokens a message | Read from the cache | Cost against the 947-token prompt |
|---|---|---|---|
| One line | 308 | 0% | 0.41x |
| Definitions | 947 | 0% | 1.00x |
| Full rules | 1,193 | 91% | **0.33x** |
| 8 examples | 1,512 | 93% | 0.36x |
| 32 examples | 4,654 | 98% | 0.66x |

The longer prompt cost a third of the shorter one. OpenAI caches only prompts of 1,024 tokens or
more, so the 947-token prompt paid full price every time.

**What this does not show:** what happens when messages arrive minutes apart. That is the run.

## Reproduce

```powershell
uv run lab economics results
```

```powershell
uv run lab economics cache-gap --dry-run
```

Neither makes a model call. The table is in [recorded.json](results/recorded.json).
