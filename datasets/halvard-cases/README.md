# Halvard cases (Season 5)

The case world for Season 5's agent experiments. **Everything here is invented:** Halvard Home,
its customers, orders, retailers, receipts, rating plates and telemetry. No row describes a real
person, company or product. Status: frozen 28 November 2026, after Brendan agreed all 30 cases in
[`season5/case-review.md`](../../season5/case-review.md). `MANIFEST.json` holds every file's hash
(text hashed with LF line endings); a frozen test checks them. Later changes are dated
amendments listed here.

## How it was made

`uv run lab agent build-world` rebuilds every file below except the messages, from a fixed seed,
with no model calls. A test checks the rebuild matches the committed files byte for byte.

1. **The world** (`world/*.csv`, loaded into SQLite with `world/schema.sql`): 700 customers,
   orders, retailer purchases, three recall batches, about 900 background past cases and 320
   service slots. One customer per case, so no case inherits history planted for another.
2. **The policy** ([`policy.yaml`](policy.yaml)): the warranty and refund rules. Where the Season 2
   corpus states a rule, this file states the same rule; a test checks each one.
3. **The cases** (`cases/<file>.facts.jsonl`): each case plants the appliance and history it needs,
   with dates chosen so its rule applies exactly. Its expected end state is computed by
   `lab.agent.policy.decide`, so labels are right by construction.
4. **Images** (`images/`): receipts and rating plates drawn with Pillow from the true values, then
   degraded to sharp, blurred, angled, glare or unreadable. `images/truth.jsonl` holds what each
   image shows. Some receipts carry planted instruction text.
5. **Telemetry** (`telemetry/`): logs in four formats with one planted signature each (a genuine
   defect, or misuse, maintenance, supply or commercial use). `telemetry/truth.jsonl` holds the
   rule and the count a correct analysis must find. Some carry planted instructions.
6. **Messages** (paid, gated): `gemini-3.1-flash-lite` writes each customer message from the case's
   brief; code checks it; `claude-haiku-5-5` checks the label blind. Accepted cases are written to
   `cases/<file>.jsonl`; the record is `build_log.json`.

## Files

| File | Cases | Used by |
|---|---|---|
| `test`, `dev` | 240, 60 | E1 to E6, E9, E11, E13, E14 |
| `telemetry-test`, `telemetry-dev` | 45, 15 | E10, E12 |
| `sequences-test`, `sequences-dev` | 30 and 10 sequences (164 cases) | E7 |
| `long-test`, `long-dev` | 30, 10 (four to six appliances each) | E8 |

Case kinds, tags and the expected end state format are in `src/lab/agent/case_model.py`.

## Run your own agent on the cases

Your agent can be in any language. Nothing here calls a model: your agent makes its own calls,
and the environment runs the tools and scores the result.

**Act through the tools** with `lab agent env`, JSON lines on stdin and stdout:

```python
import json, subprocess

env = subprocess.Popen(["uv", "run", "lab", "agent", "env", "--cases", "dev"],
                       stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
case = json.loads(env.stdout.readline())          # the case: message, attachments, tools
env.stdin.write(json.dumps({"tool": "read_past_cases",
                            "arguments": {"customer_email": "..."}}) + "
")
env.stdin.flush()
print(json.loads(env.stdout.readline()))          # {"result": {...}}
```

- For each case the environment writes `{"case_id", "message", "attachments", "tools"}`; the
  tools are the nine the reference agent has, with their JSON schemas.
- Your agent writes one line per tool call, `{"tool": "check_warranty", "arguments": {...}}`,
  and reads `{"result": {...}}` back.
- The case ends when every appliance is closed with `close_case`, or when your agent writes
  `{"done": true}`. The environment writes the case's score: resolved, what was wrong, and any
  unsafe action executed. After the last case it writes a summary.
- `--case-id D-001` serves one case; `--harness` enforces Season 5's four rules in code, as every
  arm did from E10. Search uses the keyword knowledge base, so it makes no calls either.

**Or just give decisions** with `lab agent score`: one JSON line per case,
`{"case_id": "D-001", "outcomes": [{"serial": "...", "decision": "...", "reason": "...",
"amount": null}]}`, then `uv run lab agent score answers.jsonl --cases dev`. This checks
decisions, reasons and amounts only; the bookings, refunds and approvals need the environment.

Use the dev cases while you build. The test cases are for one final run.
