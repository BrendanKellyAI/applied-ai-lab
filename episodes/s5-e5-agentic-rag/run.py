"""S5 E5: run the three arms on E5's questions, and judge every answer.

    uv run python episodes/s5-e5-agentic-rag/run.py --split dev --estimate
    uv run python episodes/s5-e5-agentic-rag/run.py --split dev \
        --prices ../../../prices.local.yaml --cache-dir ../../../.cache --env-file ../../../.env

--estimate makes no call: it counts the agent arms' tokens with an oracle on the mock provider
(one search per fact the question needs, then the reference answer) and the keyword search,
and the pipeline's from its prompts. A paid run refuses to start without
budgets.s5-e5-agentic-rag, and stops the agent arms if their spend passes it.

Writes results/<split>/<arm>/: answers.jsonl (agent arms) or the S2 log (pipeline), the judge's
raw replies, and judged.jsonl, one verdict per question.
"""

import argparse
import json
from collections.abc import Sequence
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

import yaml

from lab.agent.agent_estimate import CountingMock
from lab.agent.agentic_rag import AgentAnswer, answer_item
from lab.agent.caller import ModelCaller
from lab.agent.kb import KeywordKB, KnowledgeBase, ReferenceKB
from lab.agent.multi_questions import item, plan_items, season2
from lab.cache import ResponseCache
from lab.providers.base import GenerationRequest
from lab.providers.messages import ToolCall, user
from lab.providers.mock import MockReply
from lab.rag.config import ModelSpec, load_episode
from lab.rag.corpus import Item, Library, load_library
from lab.rag.estimate import chat_tokens
from lab.rag.judge import judge_instructions, judge_prompt
from lab.rag.prompt import instruction
from lab.rag.waves import judge

HERE = Path(__file__).parent
ROOT = HERE.parents[1]
CONFIG = HERE / "config.yaml"
BUDGET = "s5-e5-agentic-rag"
SEARCHES_NEEDED = {"two_part": 2, "bridge": 2, "not_found": 2, "single": 1}
# From S5 E1's test run: 548,459 input tokens over 93 rerank calls of the S2 reference.
RERANK_INPUT = 5_900
RERANK_OUTPUT = 50
ANSWER_OUTPUT = 120
JUDGE_OUTPUT = 300


def load_config() -> dict[str, Any]:
    return yaml.safe_load(CONFIG.read_text(encoding="utf-8"))


def load_items(split: str, *, placeholder: bool) -> list[Item]:
    path = (HERE / load_config()["questions"]).resolve() / f"{split}.jsonl"
    if path.exists():
        lines = path.read_text(encoding="utf-8").splitlines()
        return [Item.model_validate_json(line) for line in lines]
    if not placeholder:
        raise SystemExit(f"No questions at {path}: run build_questions.py first.")
    # Before the questions are written: each plan's fact sentences stand in for its question.
    s2 = season2()
    plans = [p for p in plan_items(s2) if p.split == split]
    return [
        item(s2, p, " ".join(s2.facts[f].named for f in p.facts if f) + "?") for p in plans
    ]


def base_request(spec: dict[str, Any]) -> GenerationRequest:
    return GenerationRequest(
        provider=spec["provider"],
        model=spec["model"],
        max_output_tokens=spec["max_output_tokens"],
        reasoning=spec["reasoning"],
        system="",
        # Replaced by each question's own turns in answer_item.
        messages=(user("?"),),
    )


def oracle(items: Sequence[Item]):
    """Mock replies: one search per fact the question needs, then the reference answer."""
    by_id = {i.id: i for i in items}

    def respond(request: GenerationRequest) -> MockReply:
        question = by_id[request.metadata["item"]]
        done = sum(1 for m in request.messages or () if m.role == "tool")
        if done < SEARCHES_NEEDED[question.type]:
            call = ToolCall(
                call_id=f"s{done}",
                name="search_knowledge_base",
                arguments_json=json.dumps({"query": question.question}),
            )
            return MockReply(text="", tool_calls=(call,))
        return MockReply(text=f"{question.answer} [P1]")

    return respond


def run_agent_arm(
    items: Sequence[Item], arm: dict[str, Any], caller: ModelCaller, kb: KnowledgeBase
) -> list[AgentAnswer]:
    base = base_request(load_config()["model"])

    def one(question: Item) -> AgentAnswer:
        return answer_item(
            question, caller, kb, base, searches=arm["searches"], arm=arm["name"]
        )

    with ThreadPoolExecutor(max_workers=load_config()["concurrency"]) as pool:
        return list(pool.map(one, items))


def estimate(split: str) -> list[str]:
    items = load_items(split, placeholder=True)
    config = load_config()
    kb = KeywordKB()
    lines = [f"{split}: {len(items)} questions"]
    total_judge = 0
    for arm in config["arms"]:
        if arm["kind"] == "pipeline":
            system = chat_tokens(instruction("grounded_cite"))
            answer_in = sum(
                system + chat_tokens(i.question + "\n".join(c.text for c in kb.chunks(i.question)))
                for i in items
            )
            in_tokens = answer_in + RERANK_INPUT * len(items)
            out_tokens = (ANSWER_OUTPUT + RERANK_OUTPUT) * len(items)
            passages = {i.id: kb.chunks(i.question) for i in items}
        else:
            mock = CountingMock(respond=oracle(items))
            caller = ModelCaller({"openai": mock}, ResponseCache(HERE / "results" / "dry-cache"))
            answers = run_agent_arm(items, arm, caller, kb)
            searches = sum(len(a.queries) for a in answers)
            in_tokens = caller.spend.input_tokens + RERANK_INPUT * searches
            out_tokens = caller.spend.output_tokens + RERANK_OUTPUT * searches
            passages = {a.item_id: a.chunks for a in answers}
        judge_in = sum(
            chat_tokens(judge_instructions() + judge_prompt(i, passages[i.id], i.answer))
            for i in items
        )
        total_judge += judge_in
        lines.append(
            f"{arm['name']}: gpt-6-luna input {in_tokens:,}, output {out_tokens:,}; "
            f"judge input {judge_in:,}, output {JUDGE_OUTPUT * len(items):,}"
        )
    return lines


def judge_answers(
    runner, items: Sequence[Item], answers: Sequence[AgentAnswer], folder: Path, arm: str
) -> dict[str, Any]:
    by_id = {i.id: i for i in items}
    prompts = {a.item_id: judge_prompt(by_id[a.item_id], a.chunks, a.text) for a in answers}
    spec = ModelSpec.model_validate(load_config()["judge"])
    judged, _ = judge(runner, prompts, spec, episode=BUDGET, condition=arm, folder=folder)
    return judged


def run(split: str, prices_path: Path, cache_dir: Path, env_file: Path) -> None:
    from dotenv import load_dotenv

    from lab.config import ProviderLimits
    from lab.prices import load_prices
    from lab.providers.registry import available_providers
    from lab.rag.embed import Embedder, EmbeddingStore, openai_client
    from lab.rag.pipeline import RunContext, run_condition
    from lab.runner import Runner

    prices = load_prices(prices_path)
    budget = prices.budget_for(BUDGET) if prices else None
    if budget is None:
        raise SystemExit(f"Refusing: set budgets.{BUDGET} in {prices_path} once approved.")
    load_dotenv(env_file, override=False)
    available = available_providers(["openai", "google"])
    if available.missing_keys:
        raise SystemExit(f"Missing API keys: {dict(available.missing_keys)}")
    items = load_items(split, placeholder=False)
    config = load_config()
    results = HERE / "results" / split
    cache = ResponseCache(cache_dir)
    limits = {name: ProviderLimits(max_concurrency=8) for name in available.providers}
    runner = Runner(providers=dict(available.providers), cache=cache, limits=limits)
    model_prices = {
        model: (price.input or 0.0, price.output or 0.0)
        for models in prices.prices.values()
        for model, price in models.items()
    }
    caller = ModelCaller(
        dict(available.providers),
        cache,
        requests_per_minute=config["requests_per_minute"],
        budget=budget,
        prices=model_prices,
    )
    for arm in config["arms"]:
        folder = results / arm["name"]
        folder.mkdir(parents=True, exist_ok=True)
        if arm["kind"] == "pipeline":
            episode = load_episode(HERE / "pipeline.yaml")
            library = load_library(ROOT / "datasets" / "halvard")
            library = Library.model_construct(**{**dict(library), "test": tuple(items), "dev": ()})
            embedder = Embedder(
                openai_client(),
                episode.base.embed.model,
                EmbeddingStore(cache_dir / "embeddings" / "s2.sqlite"),
            )
            context = RunContext(episode, library, embedder, runner, results, cache_root=cache_dir)
            run_condition(context, episode.conditions[0], items)
            continue
        kb = ReferenceKB(runner=runner, cache_root=cache_dir, folder=folder)
        answers = run_agent_arm(items, arm, caller, kb)
        lines = "".join(json.dumps(a.record(), ensure_ascii=False) + "\n" for a in answers)
        (folder / "answers.jsonl").write_text(lines, encoding="utf-8", newline="\n")
        judged = judge_answers(runner, items, answers, folder, arm["name"])
        rows = [
            {"id": k, "verdict": None if v.verdict is None else v.verdict.model_dump()}
            for k, v in sorted(judged.items())
        ]
        (folder / "judged.jsonl").write_text(
            "".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8", newline="\n"
        )
    spend = caller.spend
    tokens = f"input {spend.input_tokens:,}, output {spend.output_tokens:,}"
    print(f"Agent calls {spend.calls} ({tokens})")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--split", choices=("dev", "test"), required=True)
    parser.add_argument("--estimate", action="store_true")
    parser.add_argument("--prices", type=Path, default=Path("prices.local.yaml"))
    parser.add_argument("--cache-dir", type=Path, default=Path(".cache"))
    parser.add_argument("--env-file", type=Path, default=Path(".env"))
    args = parser.parse_args()
    if args.estimate:
        print("\n".join(estimate(args.split)))
        return
    run(args.split, args.prices, args.cache_dir, args.env_file)


if __name__ == "__main__":
    main()
