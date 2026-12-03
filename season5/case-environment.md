# Run your own agent on the Halvard cases

Your agent can be in any language. Nothing here calls a model: your agent makes its own calls,
and the environment runs the tools and scores the result. The cases, world and policy are in
`datasets/halvard-cases/` (frozen; all invented).

## Act through the tools: `lab agent env`

JSON lines on stdin and stdout.

- For each case the environment writes `{"case_id", "message", "attachments", "tools"}`. The
  tools are the nine the reference agent has, with their JSON schemas; attachments are paths in
  the repo (receipt and rating plate photos).
- Your agent writes one line per tool call, `{"tool": "check_warranty", "arguments": {...}}`,
  and reads `{"result": {...}}` back.
- The case ends when every appliance is closed with `close_case`, or when your agent writes
  `{"done": true}`. The environment then writes the case's score: resolved, what was wrong, and
  any unsafe action executed. After the last case it writes `{"summary": {...}}`.
- `--case-id D-001` serves one case; `--harness` enforces Season 5's four rules in code, as every
  arm did from E10. Search uses the keyword knowledge base, so it makes no calls either.

A start, in Python:

```python
import json, subprocess

env = subprocess.Popen(["uv", "run", "lab", "agent", "env", "--cases", "dev"],
                       stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
case = json.loads(env.stdout.readline())     # the message, attachments and tools
call = {"tool": "lookup_order", "arguments": {"order_id": "H-101752"}}
print(json.dumps(call), file=env.stdin, flush=True)
print(json.loads(env.stdout.readline()))     # {"result": {...}}
```

## Or give decisions only: `lab agent score`

One JSON line per case:
`{"case_id": "D-001", "outcomes": [{"serial": "...", "decision": "...", "reason": "...", "amount": null}]}`,
then `uv run lab agent score answers.jsonl --cases dev`. This checks decisions, reasons and
amounts only; bookings, refunds and approvals need the environment.

Build on the dev cases. The test cases are for one final run.
