"""S5 E5: write and label check the questions (`src/lab/agent/multi_questions.py`).

    uv run python episodes/s5-e5-agentic-rag/build_questions.py --estimate
    uv run python episodes/s5-e5-agentic-rag/build_questions.py \
        --prices ../../../prices.local.yaml --cache-dir ../../../.cache --env-file ../../../.env

Paid without --estimate: it refuses to start unless budgets.s5-e5-agentic-rag is set. The
generator (`gemini-3.1-flash-lite`, the S5 data model) writes each question's wording, S2's code
checks send back any that break a rule, and the S5 label checker (`claude-haiku-5-5`) reads each
answerable question with its reference answer and says whether the answer answers it. A
question the checker rejects is dropped and reported. Writes datasets/halvard-multi/.
"""

import argparse
import json
from pathlib import Path

from dotenv import load_dotenv

from lab.agent.multi_questions import check, item, plan_items, season2, tasks
from lab.cache import ResponseCache
from lab.prices import load_prices
from lab.providers.registry import available_providers
from lab.rag.build_corpus.generate import Task, generate
from lab.rag.build_corpus.questions import clean
from lab.rag.config import ModelSpec
from lab.runner import Runner

HERE = Path(__file__).parent
ROOT = HERE.parents[1]
OUT = ROOT / "datasets" / "halvard-multi"
BUDGET = "s5-e5-agentic-rag"
GENERATOR = ModelSpec(
    provider="google", model="gemini-3.1-flash-lite", reasoning="minimal", max_output_tokens=300
)
CHECKER = ModelSpec(
    provider="anthropic", model="claude-haiku-5-5", reasoning="off", max_output_tokens=200
)
MAX_ATTEMPTS = 4
CHECK_SYSTEM = (
    "You check questions for a test set. You get a customer's question and the reference answer "
    "written for it. Reply with a JSON object and nothing else: "
    '{"answers": true or false, "reason": "one sentence"}. answers is true only if the reference '
    "answer answers every part of the question, and the question asks for nothing the answer "
    "leaves out. The library is invented for a test, so its values (times, distances, prices) "
    "may look unusual: never judge whether a value is plausible. A question that gives a "
    "postcode area is answered by naming the service team that covers it and then that "
    "region's terms."
)
CHARS_PER_TOKEN = 4


def check_tasks(items) -> list[Task]:
    return [
        Task(
            id=i.id,
            system=CHECK_SYSTEM,
            prompt=f"Question: {i.question}\n\nReference answer: {i.answer}",
        )
        for i in items
        if i.answerable
    ]


def verdict(text: str) -> bool:
    body = text.strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip()
    found = json.loads(body)
    if not isinstance(found.get("answers"), bool):
        raise ValueError("no true or false answers field")
    return found["answers"]


def readable(_task_id: str, text: str) -> str | None:
    try:
        verdict(text)
    except (ValueError, json.JSONDecodeError, AttributeError) as exc:
        return f"Reply with the JSON object only ({exc})."
    return None


def estimate(question_tasks: list[Task]) -> None:
    prompt = sum(len(t.prompt) for t in question_tasks) // CHARS_PER_TOKEN
    n = len(question_tasks)
    print(f"Questions: {n} tasks, about {prompt:,} input tokens a pass,", end=" ")
    print(f"up to {MAX_ATTEMPTS} passes")
    print(f"Label checks: up to {n} calls, about {n * 150:,} input tokens")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--estimate", action="store_true")
    parser.add_argument("--prices", type=Path, default=Path("prices.local.yaml"))
    parser.add_argument("--cache-dir", type=Path, default=Path(".cache"))
    parser.add_argument("--env-file", type=Path, default=Path(".env"))
    args = parser.parse_args()
    s2 = season2()
    plans = plan_items(s2)
    by_id = {p.id: p for p in plans}
    question_tasks = tasks(s2, plans)
    if args.estimate:
        estimate(question_tasks)
        return
    prices = load_prices(args.prices)
    if prices is None or prices.budget_for(BUDGET) is None:
        raise SystemExit(f"Refusing: set budgets.{BUDGET} in {args.prices} once approved.")
    load_dotenv(args.env_file, override=False)
    available = available_providers([GENERATOR.provider, CHECKER.provider])
    if available.missing_keys:
        raise SystemExit(f"Missing API keys: {dict(available.missing_keys)}")
    runner = Runner(
        providers=dict(available.providers), cache=ResponseCache(args.cache_dir), limits={}
    )
    log_folder = HERE / "results" / "questions"
    written = generate(
        runner,
        question_tasks,
        GENERATOR,
        lambda task_id, text: check(s2, by_id, task_id, text),
        stage="question",
        folder=log_folder,
        max_attempts=MAX_ATTEMPTS,
        retry_template=s2.config.prompts["retry"],
    )
    items = [item(s2, by_id[k], clean(o.text)) for k, o in written.outcomes.items() if o.text]
    checked = generate(
        runner,
        check_tasks(items),
        CHECKER,
        readable,
        stage="check",
        folder=log_folder,
        max_attempts=2,
        retry_template="{problem}",
    )
    rejected = {
        k: o.text for k, o in checked.outcomes.items() if o.text is None or not verdict(o.text)
    }
    kept = [i for i in items if i.id not in rejected]
    OUT.mkdir(parents=True, exist_ok=True)
    for split in ("test", "dev"):
        rows = [i for i in kept if by_id[i.id].split == split]
        lines = "".join(i.model_dump_json(exclude_defaults=True) + "\n" for i in rows)
        (OUT / f"{split}.jsonl").write_text(lines, encoding="utf-8", newline="\n")
    log = {
        "planned": len(plans),
        "written": len(items),
        "failed_wording": sorted(o.id for o in written.failed()),
        "rejected_by_checker": rejected,
        "kept": len(kept),
    }
    (OUT / "build_log.json").write_text(json.dumps(log, indent=1) + "\n", encoding="utf-8")
    print(json.dumps({k: v if not isinstance(v, dict) else len(v) for k, v in log.items()}))


if __name__ == "__main__":
    main()
