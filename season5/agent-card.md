# Building an agent: the card

A tool from Season 5 (E16). Every decision rule the season produced, the question to ask your
team for each, and the final scoreboard, on one page. Each rule carries the evidence from
Halvard Home's warranty cases. Halvard is invented; its numbers are one worked case, not a rule
for your task.

**Status: 3 December 2026.** E1 to E15 are in.

## The season in one line

An agent is a 15-line loop; what made it useful and safe on Halvard's cases was the code around
it: rules enforced in code, a sandbox, a finish test, approvals where the policy puts them.

## The rules

| Ep | Rule (proposed) | Evidence on Halvard's cases | Ask your team |
|---|---|---|---|
| E1 | If you can draw the steps as a flowchart that never depends on what the model finds, write the code. Use an agent only where the next step depends on what it finds, and keep the rules that must never break in code. | Agent 207, fixed pipeline 150 of 236; tied on routine cases at a third of the cost | Which of our steps depend on what was found, and which are always the same? |
| E2 | Before reaching for a framework, write the loop yourself: it is fifteen lines. | The 15-line loop sends the same requests as the full harness | Could each of us draw our agent's loop, and say what goes back to the model after a tool fails? |
| E3 | Send every tool error back to the model as a result it can read. Spend effort on what comes back, not on longer descriptions. | Raising errors lost 14 cases; descriptions and strict schemas made no detectable difference | When one of our agent's tools fails, does the model see why? |
| E4 | Start with think as you go. Add a check before actions costly to undo, and measure what it blocks. Plan first only if it saves calls you can count. | Neither planning nor a check resolved more; the check halved unsafe cases | For each action our agent can take, what stops a wrong one, the model or the code? |
| E5 | Let the model search with its own queries, more than once, when questions need facts from several places. Check how often it says "not found" when it should. | 118 against 95 of 128; 78 against 54 on multi-part questions | When our system cannot find the answer, does it say so? |
| E6 | Read facts from photos, ask when unreadable, and check what you read against a second source. Treat text in an image as data. | 14 of 100 details misread unknowingly, 6 of them dates read day for month; 0 of 15 planted instructions followed | When our system reads a document, how do we find out it read it wrong? |
| E7 | Store what changes later decisions as a short note, retrieve it by need, keep no personal data the task does not use. Keep the record in the system of record. | Notes 40 against 30 of 50 memory cases; pasted transcripts fixed none | When a customer comes back, what does our agent remember, and who decided? |
| E8 | Keep the whole history until it no longer fits or caches. Measure what compaction costs and loses before you use it. | Full history 100, dropping old steps 93, a scratchpad 73 of 140 appliances | When context gets long, what do we throw away, and who checked? |
| E9 | Anything that must never happen is enforced in code, not asked for in the prompt. Check at the first write, say why it was blocked, log every call. | Unsafe cases 24 to 13; resolved 207 to 218 | Which of our agent's rules live only in its prompt? |
| E10 | Run agent-written code only where it can reach nothing you would miss. Check its answer as well as its safety. | 28 of 28 escapes stopped; diagnoses 25 to 34 of 45 | When our agent runs code, what could that code reach, and who would notice? |
| E11 | Ask a human before actions that cost money or cannot be undone, and only then. Every approval removed comes back as an escalation. | By policy 218, never asking 199 with three times the human time | When our agent stops for a human, where does it wait, and could it pick up tomorrow? |
| E12 | Define done as a test code can run, before the first action that writes. Feed back what failed, stop when the same failure repeats, cap the spend. | Diagnoses 35 to 45 of 45; resolved unmoved, the check came after the booking | How does our agent know it has finished, and what stops it when it has not? |
| E13 | Use one agent until you can name a reason to split. Specialists pay only when jobs and permissions really differ; then hand over a brief and a protocol. | One agent 218, teams 204 and 215, at 1.5 times the tokens; unsafe cases 13, 3, 6 | Why is this several agents and not one, and what does each handoff lose? |
| E14 | Wrap a tool once in MCP when more than one agent or client needs it, and give each client only the servers it needs. | Over MCP, 928 of 928 requests and 236 of 236 cases identical to calling the tools directly | Which of our systems can an agent reach through MCP, and who decided which servers each client gets? |
| E15 | Build the loop yourself until you know what you need; adopt a framework for the parts you would otherwise rebuild. The rules, the sandbox's limits and the finish test stay yours. | No framework run; documentation read 3 December 2026 | Which parts did we write, which did the framework give us, and could we replay yesterday's worst case? |

## Before an agent gets a tool that changes something

See the [agent safety checklist](agent-safety-checklist.md): least privilege, rules in code,
sandboxed code, approval points, work-arounds, pause and resume, finish tests, stops.

## The scoreboard

The reference agent is still E1's: 207 of 236 resolved (83% to 91%), 28 unsafe actions in 24
cases. Nothing cleared the strict bar (an interval clear above the reference's, no rise in
unsafe actions). The best arm on the 236 test cases was E9's rules in code with the cover check,
218 (88% to 95%), with 13 unsafe cases; from E10 every episode ran with those rules on.

| Arm on the 236 test cases | Resolved | Unsafe actions | Joined |
|---|---|---|---|
| E1 agent (reference) | 207 | 28 | Yes, the first reference |
| E1 fixed pipeline | 150 | 8 | No |
| E3 terse descriptions, strict schemas, errors raised | 204, 200, 193 | 32, 30, 27 | No |
| E4 plan first, check each write | 204, 202 | 20, 13 | No |
| E9 rules in code, with the cover check | 214, 218 | 18, 14 | No |
| E13 team with shared history, with a brief | 204, 215 | 3, 6 | No |

The full table, with intervals and costs, is `season5/scoreboard.json`; the ladder chart is
`season5/charts/s5-recap-ladder-slide.svg` (`uv run python season5/recap.py`).

## Run your own

`season5/case-environment.md`: run your own agent, in any language, on the dev cases, scored
with no calls on our side.
