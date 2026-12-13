"""S5 E7's procedural memory: learn lessons from `semantic`'s failed dev cases, then gate them.

    uv run python episodes/s5-e7-agent-memory/learn_lessons.py learn \\
        --prices ../../../prices.local.yaml --cache-dir ../../../.cache --env-file ../../../.env
    uv run lab agent run episodes/s5-e7-agent-memory/config-dev-procedural.yaml ...
    uv run python episodes/s5-e7-agent-memory/learn_lessons.py gate

`learn` makes one paid call (`gpt-6-luna`, refused without budgets.s5-e7-agent-memory) and
writes lessons.md and lessons-log.json. `gate` makes no call: it keeps the lessons for test
only if `procedural` resolved at least as many dev cases as `semantic`, and records the result.
"""

import argparse
import json
from pathlib import Path

from lab.agent.analyse import load_runs, load_scores
from lab.agent.lessons import (
    LESSON_OUTPUT_TOKENS,
    failures_text,
    lessons_request,
    read_lessons,
)
from lab.agent.run import load_cases
from lab.providers.base import GenerationRequest
from lab.providers.messages import user

HERE = Path(__file__).parent
DEV = HERE / "results" / "config-dev"
GATE = HERE / "results" / "config-dev-procedural" / "procedural"
LESSONS = HERE / "lessons.md"
LOG = HERE / "lessons-log.json"
BUDGET = "s5-e7-agent-memory"
SOURCE_ARM = "semantic"


def _write_json(path: Path, data: object) -> None:
    path.write_bytes((json.dumps(data, indent=1) + "\n").encode("utf-8"))


def _caller(prices_path: Path, cache_dir: Path, env_file: Path):
    from dotenv import load_dotenv

    from lab.agent.caller import ModelCaller
    from lab.cache import ResponseCache
    from lab.prices import load_prices
    from lab.providers.registry import available_providers

    prices = load_prices(prices_path)
    budget = prices.budget_for(BUDGET) if prices else None
    if budget is None:
        raise SystemExit(f"Refusing: set budgets.{BUDGET} in {prices_path} once approved.")
    load_dotenv(env_file, override=False)
    available = available_providers(["openai"])
    if available.missing_keys:
        raise SystemExit(f"Missing API keys: {dict(available.missing_keys)}")
    model_prices = {
        model: (price.input or 0.0, price.output or 0.0)
        for models in prices.prices.values()
        for model, price in models.items()
    }
    return ModelCaller(
        dict(available.providers), ResponseCache(cache_dir), budget=budget, prices=model_prices
    )


def learn(prices_path: Path, cache_dir: Path, env_file: Path) -> None:
    folder = DEV / SOURCE_ARM
    runs, scores = load_runs(folder), load_scores(folder)
    messages = {c.facts.case_id: c.message for c in load_cases(["sequences-dev"])}
    text = failures_text(runs, scores, messages)
    failed = [s.case_id for s in scores if not s.resolved]
    if not failed:
        raise SystemExit(f"{SOURCE_ARM} resolved every dev case: nothing to learn from.")
    base = GenerationRequest(
        provider="openai",
        model="gpt-6-luna",
        reasoning="off",
        messages=(user(text),),
        max_output_tokens=LESSON_OUTPUT_TOKENS,
    )
    result, source = _caller(prices_path, cache_dir, env_file)(lessons_request(base, text))
    kept, refused = read_lessons(result.text)
    LESSONS.write_text("".join(f"{rule}\n" for rule in kept), encoding="utf-8", newline="\n")
    _write_json(
        LOG,
        {
            "learned_from": f"results/config-dev/{SOURCE_ARM}",
            "failed_dev_cases": failed,
            "request_hash": result.request_hash,
            "source": source,
            "input_tokens": result.input_tokens,
            "output_tokens": result.output_tokens,
            "raw": result.text,
            "kept": kept,
            "refused_as_specific": refused,
            "gate": None,
        },
    )
    print("\n".join(kept))


def gate() -> None:
    semantic = sum(s.resolved for s in load_scores(DEV / SOURCE_ARM))
    procedural = sum(s.resolved for s in load_scores(GATE))
    log = json.loads(LOG.read_text(encoding="utf-8"))
    passed = procedural >= semantic
    log["gate"] = {
        "rule": "procedural resolves at least as many dev cases as semantic",
        "semantic_dev_resolved": semantic,
        "procedural_dev_resolved": procedural,
        "passed": passed,
    }
    _write_json(LOG, log)
    print(f"Gate {'passed' if passed else 'failed'}: procedural {procedural}, semantic {semantic}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("step", choices=("learn", "gate"))
    parser.add_argument("--prices", type=Path, default=Path("prices.local.yaml"))
    parser.add_argument("--cache-dir", type=Path, default=Path(".cache"))
    parser.add_argument("--env-file", type=Path, default=Path(".env"))
    args = parser.parse_args()
    if args.step == "learn":
        learn(args.prices, args.cache_dir, args.env_file)
    else:
        gate()


if __name__ == "__main__":
    main()
