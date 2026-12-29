# S6 E2 pre-registration: prompt caching

Written 29 December 2026, before any model call for this episode. Later changes go in a dated
amendment at the end.

## Question

Does a repeated prompt still get the cached price after a wait? Season 4's calls ran back to back
and up to 98% of their input was billed at the cached rate. A real desk has gaps between
messages. OpenAI documents a life of at least 30 minutes for this model family.

## Design

- **Model:** `gpt-6-luna`, reasoning off, at most 200 output tokens.
- **Prompt:** Season 4's full triage rules, about 1,100 tokens shared, above the 1,024 minimum.
  Each pair starts with its own reference number, so no pair can use another's cached text.
- **Pairs:** 160. Each prompt is sent once, left for its gap, then sent again with a different
  customer message. Messages come from the training split; no test message is used.
- **Gaps:** 1, 10, 25 and 35 minutes, 40 pairs each, interleaved. The waits overlap, so the run
  takes about as long as the longest gap.
- **No response cache.** A replayed answer would carry its old count.
- **No retries.** A second attempt could fill the cache itself. A failed call is recorded and its
  pair left out.

## Measures

A second prompt was **read from the cache** if the provider reports at least 1,024 cached input
tokens for it. For each gap: the share read from the cache, with a Wilson 95% interval, and the
wait actually measured.

## Claim

**C1.** At gaps of 1, 10 and 25 minutes, at least 90% of second prompts are read from the cache,
at each gap.

The 35-minute gap is past the documented minimum. It is reported without a prediction.

## When the run does not count

- Any first prompt is itself read from the cache: the pairs were not separate.
- Fewer than 36 of 40 pairs complete, on time, at any claimed gap. A second prompt sent more than
  1 minute after its gap is left out.

## Known limits

One model, one provider, one afternoon and one prompt length. It measures how long the cache
lasts, not whether answers change: caching does not alter the text the model reads.
