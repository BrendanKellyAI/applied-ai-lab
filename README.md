# applied-ai-lab

The code behind every technical field note in the applied AI series by Brendan Kelly. Each field
note answers one practical question with a small, reproducible experiment, and every result in
the series can be reproduced from this repository.

## Principles

- **Reproducible by readers.** Anyone with one provider API key can rerun an experiment with a
  single command.
- **Vendor neutral.** Models are called through each maker's own API. No cloud platform sits in
  the middle.
- **Cheap to rerun.** Every response is cached, so analysis never pays for the same tokens twice.
- **Honest.** Every result records exactly how it was produced, including its limitations.
- **Public data only.** Every dataset is public domain or generated here.

## Field notes

| Episode | Question | Folder |
|---|---|---|
| S1 E7 | Does a fact's position in a long context affect whether a model retrieves it? | [field-notes/s1-e7-lost-in-the-middle](field-notes/s1-e7-lost-in-the-middle/) |
| S1 E10 | For which tasks does turning reasoning on improve accuracy enough to justify the cost? | [field-notes/s1-e10-reasoning-vs-standard](field-notes/s1-e10-reasoning-vs-standard/) |
| S2 E11 | Does requiring a citation change what a model says, or only how it says it? | [field-notes/s2-e11-citation-rule](field-notes/s2-e11-citation-rule/) |
| S2 E12 | What changes when the embedding model does, and what does re-embedding cost? | [field-notes/s2-e12-embedding-swap](field-notes/s2-e12-embedding-swap/) |
| S2 E13 | On the same questions, when does sending everything beat a retrieval pipeline? | [field-notes/s2-e13-long-context-or-retrieval](field-notes/s2-e13-long-context-or-retrieval/) |
| S3 E3 | Does a public leaderboard's ranking hold on your own task? | [field-notes/s3-e3-leaderboard](field-notes/s3-e3-leaderboard/) |
| S3 E7 | Does improving your own system beat paying for a bigger model? | [field-notes/s3-e7-data-or-model](field-notes/s3-e7-data-or-model/) |
| S3 E9 | What breaks when you switch provider, or the provider updates the model? | [field-notes/s3-e9-model-change](field-notes/s3-e9-model-change/) |

Each field note folder holds its config, the code that builds its data and analyses its
results, and a README with the question, method, results, limitations, and how to reproduce it.
Sources and licences for every dataset are in [datasets/README.md](datasets/README.md).

Season 2 runs every episode on one retrieval pipeline (`src/lab/rag/`), one library
(`datasets/halvard`) and one test set. The reference system, its history and the season
scoreboard are in [season2/](season2/).

Season 3, AI strategy, is a leadership season. Its running case, Halvard Home (the invented firm
behind the Season 2 library), scores eight candidate use cases against a rule fixed in advance.
The case, the scorecard and one-page strategy templates, and the strategy card are in
[season3/](season3/). `uv run lab strategy score <scorecard.csv>` scores your own use cases
with no key and no call.

Season 4, adapting models, changes how a model behaves rather than what it knows: instructions,
examples, structured output, fine-tuning and distillation. It runs two Halvard tasks, triage
and house style replies (`datasets/halvard-tasks`, frozen), through prompted arms on the
cheapest API model and adapter-tuned small open models on Colab. The season guide, scoreboard,
fine-tuning readiness checklist and decision card are in [season4/](season4/); the episodes are
in `episodes/s4-*`. `uv run lab adapt score <predictions.jsonl> --split test` scores your own
triage predictions with no key and no call. The short version: write the rules down first;
on triage nothing later beat written definitions, and on house style a tuned small model beat
the best prompt (293 against 262 of 300).

Season 5, building agents, runs one agent on Halvard Home's warranty cases
(`datasets/halvard-cases`, frozen): 555 cases with orders, photos and appliance logs, scored in
code against a written policy. The loop is in `src/lab/agent/`; every episode changes one part
around it (tools, patterns, memory, context, rules in code, a sandbox, approvals, a finish test,
a team, MCP). The season guide, scoreboard, agent card and agent safety checklist are in
[season5/](season5/). `uv run lab agent env` serves the dev cases to your own agent, in any
language, as JSON lines, and `uv run lab agent score` scores its end states, with no key and no
call (guide: [season5/case-environment.md](season5/case-environment.md)); `uv run lab agent
mcp-serve` serves one case's tools to any MCP client. The short version: one agent with its
rules enforced in code did best (218 against the first agent's 207 of 236, with unsafe actions
in 13 cases against 24).

Season 6, AI economics, is the second leadership season. It prices what Seasons 2 to 5 built,
from the token counts they recorded, at list prices kept in one dated file
([season6/rates.yaml](season6/rates.yaml)). The season guide, economics card and business case
template are in [season6/](season6/). `uv run lab economics cost` prices one task from your own
token counts, and `uv run lab economics case --assumptions <file>` runs the business case on your
own inputs, with no key and no call. The short version: the model bill was under 0.3% of the cost
of owning any of the three systems; people's time, upkeep and the cost of mistakes decided what
was worth funding.

## Episode code

| Episode | Sample | Folder |
|---|---|---|
| S1 E1 | Your first API call | [episodes/s1-e1-one-token-at-a-time](episodes/s1-e1-one-token-at-a-time/) |
| S1 E2 | The same sentence, counted in tokens in three languages | [episodes/s1-e2-tokens](episodes/s1-e2-tokens/) |
| S1 E3 | Embeddings: how close texts are in meaning, and where closeness misleads | [episodes/s1-e3-embeddings](episodes/s1-e3-embeddings/) |
| S1 E4 | Attention: where GPT-2 looks from the word "it", measured | [episodes/s1-e4-attention](episodes/s1-e4-attention/) |
| S1 E5 | The transformer: reading a prompt against writing one, timed on GPT-2, and its size measured | [episodes/s1-e5-the-transformer](episodes/s1-e5-the-transformer/) |
| S1 E6 | Context windows: two silent failures at the edge, an answer cut off and instructions trimmed away | [episodes/s1-e6-context-windows](episodes/s1-e6-context-windows/) |
| S1 E8 | Sampling: GPT-2's real next-token odds, how temperature reshapes them, and what repeated calls return | [episodes/s1-e8-sampling](episodes/s1-e8-sampling/) |
| S1 E9 | Hallucination: whether a model describes invented Acts and papers as real, and whether "say if you do not know" helps | [episodes/s1-e9-hallucination](episodes/s1-e9-hallucination/) |
| S2 E2 | Your first RAG system: every stage end to end with naive defaults | [episodes/s2-e2-first-rag-system](episodes/s2-e2-first-rag-system/) |
| S2 E3 | Measuring it: recall at 5, Wilson intervals, and checking the judge | [episodes/s2-e3-measuring](episodes/s2-e3-measuring/) |
| S2 E4 | Chunking: fixed windows against document structure | [episodes/s2-e4-chunking](episodes/s2-e4-chunking/) |
| S2 E5 | Search: keyword, vector and hybrid | [episodes/s2-e5-search](episodes/s2-e5-search/) |
| S2 E6 | Rewriting the question: rewrite, split and follow-up resolution | [episodes/s2-e6-rewriting](episodes/s2-e6-rewriting/) |
| S2 E7 | Reranking: a cross-encoder and an LLM reranker | [episodes/s2-e7-reranking](episodes/s2-e7-reranking/) |
| S2 E8 | Filters, permissions and fresh documents | [episodes/s2-e8-filters](episodes/s2-e8-filters/) |
| S2 E9 | Building the prompt: how many passages, in what order, and "not found" | [episodes/s2-e9-building-the-prompt](episodes/s2-e9-building-the-prompt/) |
| S2 E10 | Grounding and citations, checked in code | [episodes/s2-e10-grounding-and-citations](episodes/s2-e10-grounding-and-citations/) |
| S2 E14 | Tracing a wrong answer to the stage that lost the passage | [episodes/s2-e14-tracing](episodes/s2-e14-tracing/) |
| S4 E1 | The baseline: what a one-line prompt gets right on triage and replies | [episodes/s4-e1-baseline](episodes/s4-e1-baseline/) |
| S4 E2 | Instructions first: written definitions against a one-line prompt | [episodes/s4-e2-instructions-first](episodes/s4-e2-instructions-first/) |
| S4 E3 | How many examples: random against similar, and what each costs | [episodes/s4-e3-how-many-examples](episodes/s4-e3-how-many-examples/) |
| S4 E4 | Making output a contract: free text, JSON mode and a schema | [episodes/s4-e4-making-output-a-contract](episodes/s4-e4-making-output-a-contract/) |
| S4 E5 | Field note: does fine-tuning beat a good prompt? | [episodes/s4-e5-does-fine-tuning-beat-a-good-prompt](episodes/s4-e5-does-fine-tuning-beat-a-good-prompt/) |
| S4 E6 | How much data does tuning need? A learning curve | [episodes/s4-e6-how-much-data-does-tuning-need](episodes/s4-e6-how-much-data-does-tuning-need/) |
| S4 E7 | Teaching a house style: guide, examples and tuning | [episodes/s4-e7-teaching-a-house-style](episodes/s4-e7-teaching-a-house-style/) |
| S4 E8 | Field note: can fine-tuning teach facts? Tuning against retrieval on Season 2's questions | [episodes/s4-e8-can-fine-tuning-teach-facts](episodes/s4-e8-can-fine-tuning-teach-facts/) |
| S4 E9 | Distillation: a big model labels the training data for a small one | [episodes/s4-e9-distillation-a-big-model-teaches-a-small-one](episodes/s4-e9-distillation-a-big-model-teaches-a-small-one/) |
| S4 E10 | Field note: what tuning breaks outside the task it was tuned for | [episodes/s4-e10-what-does-tuning-break](episodes/s4-e10-what-does-tuning-break/) |
| S4 E11 | Where your tuned model runs: a laptop against a free cloud GPU | [episodes/s4-e11-where-your-tuned-model-runs](episodes/s4-e11-where-your-tuned-model-runs/) |
| S4 E12 | Prompt, retrieve, or tune? The season's decision card | [season4/decision-card.md](season4/decision-card.md) |
| S4 E13 | Season 4 recap: the two task ladders and every claim | [season4/recap.py](season4/recap.py) |
| S5 E1 | Agents or fixed pipelines | [episodes/s5-e1-agents-or-pipelines](episodes/s5-e1-agents-or-pipelines/) |
| S5 E2 | Tool calling: building the agent loop from scratch | [episodes/s5-e2-tool-calling-loop](episodes/s5-e2-tool-calling-loop/) |
| S5 E3 | Tool design: descriptions, schemas and error messages | [episodes/s5-e3-tool-design](episodes/s5-e3-tool-design/) |
| S5 E4 | Agent patterns: ReAct, plan-and-execute and reflection | [episodes/s5-e4-agent-patterns](episodes/s5-e4-agent-patterns/) |
| S5 E5 | Agentic RAG: letting the agent decide what to search for | [episodes/s5-e5-agentic-rag](episodes/s5-e5-agentic-rag/) |
| S5 E6 | Multimodal agents: reading facts from images | [episodes/s5-e6-multimodal-agents](episodes/s5-e6-multimodal-agents/) |
| S5 E7 | Agent memory | [episodes/s5-e7-agent-memory](episodes/s5-e7-agent-memory/) |
| S5 E8 | Context management for long tasks | [episodes/s5-e8-context-management](episodes/s5-e8-context-management/) |
| S5 E9 | The agent harness: rules enforced in code | [episodes/s5-e9-agent-harness](episodes/s5-e9-agent-harness/) |
| S5 E10 | Sandboxing the code an agent writes | [episodes/s5-e10-sandboxing](episodes/s5-e10-sandboxing/) |
| S5 E11 | Human in the loop: approvals, pause and resume | [episodes/s5-e11-human-in-the-loop](episodes/s5-e11-human-in-the-loop/) |
| S5 E12 | Self-checking loops: a finish test in code | [episodes/s5-e12-self-checking-loops](episodes/s5-e12-self-checking-loops/) |
| S5 E13 | Multi-agent systems: one agent or several specialists | [episodes/s5-e13-multi-agent-systems](episodes/s5-e13-multi-agent-systems/) |
| S5 E14 | MCP: sharing tools with the Model Context Protocol | [episodes/s5-e14-mcp](episodes/s5-e14-mcp/) |
| S5 E15 | Agent frameworks: build the loop or adopt one | [episodes/s5-e15-agent-frameworks](episodes/s5-e15-agent-frameworks/) |
| S5 E16 | Season 5 recap: the agent card and the ladder | [season5/agent-card.md](season5/agent-card.md) |
| S6 E1 | Token pricing: one bill, line by line | [episodes/s6-e1-token-pricing](episodes/s6-e1-token-pricing/) |
| S6 E2 | Prompt caching: how long a repeated prompt stays cheap | [episodes/s6-e2-prompt-caching](episodes/s6-e2-prompt-caching/) |
| S6 E3 | Unit economics: the cost of each completed task | [episodes/s6-e3-unit-economics](episodes/s6-e3-unit-economics/) |
| S6 E4 | The cost of errors and human review | [episodes/s6-e4-cost-of-errors](episodes/s6-e4-cost-of-errors/) |
| S6 E5 | AI cost forecasting: estimates against what was used | [episodes/s6-e5-cost-forecasting](episodes/s6-e5-cost-forecasting/) |
| S6 E6 | Total cost of ownership over three years | [episodes/s6-e6-total-cost-of-ownership](episodes/s6-e6-total-cost-of-ownership/) |
| S6 E7 | Model routing: the most a router could gain | [episodes/s6-e7-model-routing](episodes/s6-e7-model-routing/) |
| S6 E8 | Self-hosting an open model against an API | [episodes/s6-e8-self-hosting](episodes/s6-e8-self-hosting/) |
| S6 E9 | Switching costs: changing model or provider | [episodes/s6-e9-switching-costs](episodes/s6-e9-switching-costs/) |
| S6 E10 | AI vendor pricing: per token, per seat or per outcome | [episodes/s6-e10-vendor-pricing](episodes/s6-e10-vendor-pricing/) |
| S6 E11 | The AI business case: costs, payback and when to stop | [episodes/s6-e11-business-case](episodes/s6-e11-business-case/) |
| S6 E12 | Season 6 recap: the economics card | [season6/economics-card.md](season6/economics-card.md) |

## Reproduce a result for free

Published results are committed, so the charts and tables can be rebuilt with no API key and at
no cost:

```bash
uv sync
uv run lab analyse field-notes/s1-e7-lost-in-the-middle/config.yaml
```

The rest of this page is for rerunning an experiment against current models with your own keys.

## Setup

You need Python 3.12 or later and [uv](https://docs.astral.sh/uv/getting-started/installation/),
which installs everything else.

Install uv on macOS or Linux:

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

Or on Windows, in PowerShell:

```powershell
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

Then clone the repository and install its dependencies:

```bash
git clone https://github.com/BrendanKellyAI/applied-ai-lab.git
cd applied-ai-lab
uv sync
```

### API keys

Copy the example file and add a key for each provider you want to use. One key is enough to
reproduce part of an experiment.

```bash
cp .env.example .env
```

| Variable | Provider | Notes |
|---|---|---|
| `OPENAI_API_KEY` | OpenAI | |
| `ANTHROPIC_API_KEY` | Anthropic | |
| `ANTHROPIC_WORKSPACE_ID` | Anthropic | Only if your key is not scoped to a single workspace. Without it, every request is refused |
| `GOOGLE_API_KEY` | Google | `GEMINI_API_KEY` also works. On the Gemini free tier you are limited to a few requests per minute; see below |

`.env` is gitignored. Keys are never printed, logged, cached, or written to results.

### Check your keys first: `lab smoke`

Before spending anything on an experiment, run the smoke test:

```bash
uv run lab smoke
```

It makes a few tiny calls per model: one with reasoning at its lowest setting and a trivial
prompt, and one with high reasoning, thinking shown, and a small puzzle that needs reasoning. It
then prints every result field, including the model version the provider actually returned,
token counts, and time to the first answer token and to the first thinking. It fails if a field
is missing, if a model reports reasoning tokens with reasoning off, or if a model does not think
when thinking is shown.

Providers without a key are skipped. Responses are cached, so running it again makes no new
calls; `uv run lab smoke --fresh` re-measures with new calls.

**Changing the models it checks.** Edit [`smoke.yaml`](smoke.yaml) to add the models you plan to
use. Every model must be listed in
[`src/lab/providers/capabilities.yaml`](src/lab/providers/capabilities.yaml), which records the
reasoning levels, temperature support, and output limits each model accepts. A setting a model
does not accept is refused before any call is made, never quietly changed.

## Running an experiment

```bash
uv run lab estimate <config.yaml>          # tokens and cost; makes no API calls
uv run lab run <config.yaml> --pilot       # the small pilot the config defines
uv run lab run <config.yaml> --fresh       # the full experiment, into a separate folder
uv run lab analyse <config.yaml>           # score, tabulate, and chart the results
```

**Estimate first.** `lab estimate` shows tokens for the pilot and the full run. To see costs,
copy `prices.example.yaml` to `prices.local.yaml` (gitignored), fill in current prices from each
provider's pricing page, and set a budget per experiment. `lab run` then refuses to start if the
calls it would make are estimated to cost more than that budget. Published results never include
prices.

**Pilot next.** Each config defines a small pilot that covers every model and condition for a few
percent of the cost. It tests prompts, parsing, and output limits before the budget is spent.

**Rerunning is safe.** `lab run` validates every planned call before sending any, writes each
result the moment it arrives, and never repeats a call that is already complete. Interrupting a
run and running the same command again picks up where it stopped, and failed calls are retried.

**Your results stay separate.** Without `--fresh`, `lab run` resumes into the field note's
committed `results/` folder. With `--fresh`, it makes new calls into a separate, gitignored
`results-fresh/` folder, leaving the published results untouched. Point `lab analyse` at it with
`--results`.

**One key is enough.** `--provider openai` (or `anthropic`, or `google`) runs one provider's share
of the grid. A pilot run with `--provider` makes exactly the pilot calls for that provider.

### Rate limits

Each config sets conservative request limits for entry-level API tiers. If your account allows
more, raise `limits` in the config locally; if a provider returns rate limit errors, lower them.
The Gemini API's free tier allows only a few requests per minute, so a Google run on a free-tier
key will be slow and may need several passes. Failed calls are retried on the next run.

## Development

```bash
uv run pytest               # with a coverage gate of 85%
uv run ruff check
uv run ruff format --check
```

Every provider test uses mocked SDK responses, so the test suite makes no API calls and needs no
keys.

## Licence

MIT. See [LICENSE](LICENSE).
