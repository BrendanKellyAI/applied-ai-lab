"""S5 E5's analysis and pre-registered claims, from the committed test run. No model calls.

    uv run python episodes/s5-e5-agentic-rag/analyse.py

Writes results/analysis.json and results/claims.json. Model costs are `gpt-6-luna` only (the
answers and the rerank calls; the judge and the query embeddings are left out) and leave the
repo as ratios to the pipeline. Every input token is priced at the full rate: the run's cache
hits depend on what earlier runs had already sent, not on the arm.
"""

import json
from collections import Counter
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from lab.agent.arm_report import model_prices
from lab.rag.compare import exact_mcnemar, holm
from lab.rag.corpus import Item
from lab.scoring import wilson_interval

HERE = Path(__file__).parent
RESULTS = HERE / "results"
TEST = RESULTS / "test"
ROOT = HERE.parents[1]
MAIN_CHECKOUT = ROOT.parents[2] if ROOT.parent.name == "worktrees" else ROOT
QUESTIONS = ROOT / "datasets" / "halvard-multi" / "test.jsonl"
ARMS = ("pipeline", "agent", "agent-capped")
REFERENCE = "pipeline"
CAPS = {"agent": 8, "agent-capped": 2}
TYPES = ("two_part", "bridge", "single", "not_found")
MULTI = ("two_part", "bridge")
P_BELOW = 0.05
C2_MARGIN = 2
C2_COST_SHARE = 0.5
SERVICE_POLICY = "POL-SER@"


@dataclass(frozen=True)
class Tokens:
    input: int = 0
    output: int = 0

    def __add__(self, other: "Tokens") -> "Tokens":
        return Tokens(self.input + other.input, self.output + other.output)


@dataclass(frozen=True)
class Arm:
    """One arm's test run: whether each question was right, its searches, its tokens."""

    right: Mapping[str, bool]
    searches: Mapping[str, int]
    answer: Mapping[str, Tokens]
    rerank: Mapping[str, Tokens]
    judge: Tokens
    answers: Mapping[str, str]
    passages: Mapping[str, tuple[str, ...]]


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]


def load_items() -> dict[str, Item]:
    lines = QUESTIONS.read_text(encoding="utf-8").splitlines()
    return {i.id: i for i in map(Item.model_validate_json, lines)}


def is_right(item: Item, verdict: Mapping[str, Any] | None) -> bool:
    """Right as in Season 2: correct and faithful, or declined when the library cannot answer."""
    if verdict is None:
        return False
    if item.answerable:
        return bool(verdict["correct"] and verdict["faithful"])
    return bool(verdict["declined"])


def raw_tokens(path: Path) -> dict[str, Tokens]:
    """Tokens per cell item in a raw call log; the last row for an item wins."""
    out = {}
    for row in read_jsonl(path):
        result = row.get("result")
        if result:
            out[row["cell"]["item"]] = Tokens(result["input_tokens"], result["output_tokens"])
    return out


def total(tokens: Mapping[str, Tokens]) -> Tokens:
    return sum(tokens.values(), Tokens())


def load_pipeline(items: Mapping[str, Item]) -> Arm:
    folder = TEST / "pipeline"
    rows = {r["item_id"]: r for r in read_jsonl(folder / "log.jsonl")}
    return Arm(
        right={k: is_right(items[k], rows[k]["verdict"]) for k in items},
        searches=dict.fromkeys(items, 1),
        answer=raw_tokens(folder / "raw-answer.jsonl"),
        rerank=raw_tokens(folder / "raw-rerank.jsonl"),
        judge=total(raw_tokens(folder / "raw-judge.jsonl")),
        answers={k: rows[k]["answer"]["text"] for k in items},
        passages={k: tuple(rows[k]["prompt_chunks"]) for k in items},
    )


def load_agent(items: Mapping[str, Item], name: str) -> Arm:
    """An agent arm. Its rerank calls are logged per search, not per question, so each question
    is given the arm's mean rerank tokens a search times its searches."""
    folder = TEST / name
    answers = {r["id"]: r for r in read_jsonl(folder / "answers.jsonl")}
    verdicts = {r["id"]: r["verdict"] for r in read_jsonl(folder / "judged.jsonl")}
    reranks = [r["result"] for r in read_jsonl(folder / "raw-rerank.jsonl") if r.get("result")]
    calls = max(1, len(reranks))
    mean_in = sum(r["input_tokens"] for r in reranks) / calls
    mean_out = sum(r["output_tokens"] for r in reranks) / calls
    searches = {k: answers[k]["searches"] for k in items}
    return Arm(
        right={k: is_right(items[k], verdicts.get(k)) for k in items},
        searches=searches,
        answer={k: Tokens(answers[k]["input_tokens"], answers[k]["output_tokens"]) for k in items},
        rerank={
            k: Tokens(round(mean_in * n), round(mean_out * n)) for k, n in searches.items()
        },
        judge=total(raw_tokens(folder / "raw-judge.jsonl")),
        answers={k: answers[k]["answer"] for k in items},
        passages={k: tuple(answers[k]["chunk_ids"]) for k in items},
    )


def share(count: int, of: int) -> dict[str, Any]:
    rate, low, high = wilson_interval(count, of)
    return {"right": count, "of": of, "rate": round(rate, 4), "low": round(low, 4),
            "high": round(high, 4)}


def ids_of(items: Mapping[str, Item], types: Sequence[str]) -> list[str]:
    return [k for k, i in items.items() if i.type in types]


def by_type(arm: Arm, items: Mapping[str, Item]) -> dict[str, dict[str, Any]]:
    out = {}
    for kind in TYPES:
        ids = ids_of(items, (kind,))
        out[kind] = share(sum(arm.right[k] for k in ids), len(ids))
    return out


def search_report(arm: Arm, cap: int | None) -> dict[str, Any]:
    counts = Counter(arm.searches.values())
    report: dict[str, Any] = {
        "mean": round(sum(arm.searches.values()) / len(arm.searches), 2),
        "distribution": {str(n): counts[n] for n in sorted(counts)},
    }
    if cap is not None:
        report["hit_cap"] = counts[cap]
    return report


def bridges_without_postcode_passage(arm: Arm, items: Mapping[str, Item]) -> dict[str, int]:
    """Bridge questions judged right although the arm was never given a Service policy passage,
    the only place postcode areas are mapped to regions: the region came from the model's own
    knowledge of UK postcodes, which the judge did not catch."""
    bridges = ids_of(items, ("bridge",))
    unseen = [k for k in bridges if not any(p.startswith(SERVICE_POLICY) for p in arm.passages[k])]
    return {"not_given": len(unseen), "right_anyway": sum(arm.right[k] for k in unseen)}


def per_question(arm: Arm, ids: Sequence[str]) -> dict[str, float]:
    answer = sum((arm.answer[k] for k in ids), Tokens())
    rerank = sum((arm.rerank[k] for k in ids), Tokens())
    n = len(ids)
    return {
        "answer_input": round(answer.input / n),
        "answer_output": round(answer.output / n),
        "rerank_input": round(rerank.input / n),
        "rerank_output": round(rerank.output / n),
    }


def cost(arm: Arm, ids: Sequence[str], prices: tuple[float, float, float]) -> float:
    """`gpt-6-luna` cost per question over `ids`, every input token at the full rate."""
    tokens = sum((arm.answer[k] + arm.rerank[k] for k in ids), Tokens())
    return (tokens.input * prices[0] + tokens.output * prices[2]) / 1e6 / len(ids)


def cost_ratios(
    arms: Mapping[str, Arm], items: Mapping[str, Item], prices: tuple[float, float, float] | None
) -> dict[str, dict[str, float]] | None:
    if prices is None:
        return None
    every = list(items)
    single = ids_of(items, ("single",))
    multi = ids_of(items, MULTI)
    ref = arms[REFERENCE]

    def per_right(arm: Arm) -> float:
        return cost(arm, every, prices) * len(every) / max(1, sum(arm.right.values()))

    out = {}
    for name, arm in arms.items():
        out[name] = {
            "per_question": round(cost(arm, every, prices) / cost(ref, every, prices), 4),
            "per_right_answer": round(per_right(arm) / per_right(ref), 4),
            "per_single_question": round(
                cost(arm, single, prices) / cost(ref, single, prices), 4
            ),
            "per_multi_part_question": round(
                cost(arm, multi, prices) / cost(ref, multi, prices), 4
            ),
        }
    return out


def mcnemar(a: Arm, b: Arm, ids: Sequence[str]) -> dict[str, Any]:
    """Exact McNemar, paired by question: `a` against `b`."""
    only_a = sum(a.right[k] and not b.right[k] for k in ids)
    only_b = sum(b.right[k] and not a.right[k] for k in ids)
    return {
        "questions": len(ids),
        "a_right": sum(a.right[k] for k in ids),
        "b_right": sum(b.right[k] for k in ids),
        "only_a": only_a,
        "only_b": only_b,
        "p": float(f"{exact_mcnemar(only_a, only_b):.3g}"),
    }


def tests(arms: Mapping[str, Arm], items: Mapping[str, Item]) -> dict[str, Any]:
    """C1 (agent against pipeline on the multi-part questions) and the reported comparisons:
    every pair of arms on all 128 questions, Holm adjusted together."""
    every = list(items)
    pairs = {
        "agent_vs_pipeline": ("agent", "pipeline"),
        "agent_capped_vs_pipeline": ("agent-capped", "pipeline"),
        "agent_vs_agent_capped": ("agent", "agent-capped"),
    }
    overall = {key: mcnemar(arms[a], arms[b], every) for key, (a, b) in pairs.items()}
    adjusted = holm({key: row["p"] for key, row in overall.items()})
    by_kind = {
        kind: mcnemar(arms["agent"], arms["pipeline"], ids_of(items, (kind,))) for kind in TYPES
    }
    return {
        "C1": mcnemar(arms["agent"], arms["pipeline"], ids_of(items, MULTI)),
        "overall": {k: {**row, "p_holm": round(adjusted[k], 6)} for k, row in overall.items()},
        "agent_vs_pipeline_by_type": by_kind,
    }


def claims(
    analysis: Mapping[str, Any], ratios: Mapping[str, Mapping[str, float]] | None
) -> list[dict[str, Any]]:
    c1 = analysis["tests"]["C1"]
    single = {name: analysis["arms"][name]["by_type"]["single"]["right"] for name in ARMS}
    share_of_agent = None
    if ratios is not None:
        share_of_agent = round(
            ratios["pipeline"]["per_single_question"] / ratios["agent"]["per_single_question"], 4
        )
    accurate = single["pipeline"] >= single["agent"] - C2_MARGIN
    cheaper = share_of_agent is not None and share_of_agent <= C2_COST_SHARE
    return [
        {
            "id": "C1",
            "title": "Multi-part questions need the agent",
            "held": c1["a_right"] > c1["b_right"] and c1["p"] < P_BELOW,
            "detail": {**c1, "a": "agent", "b": "pipeline"},
        },
        {
            "id": "C2",
            "title": "Single-fact questions do not",
            "held": accurate and cheaper,
            "detail": {
                "pipeline_right": single["pipeline"],
                "agent_right": single["agent"],
                "of": analysis["arms"]["pipeline"]["by_type"]["single"]["of"],
                "accuracy_held": accurate,
                "pipeline_cost_as_share_of_agent": share_of_agent,
                "cost_held": cheaper,
            },
        },
    ]


def arm_report(arm: Arm, items: Mapping[str, Item], cap: int | None) -> dict[str, Any]:
    every = list(items)
    multi = ids_of(items, MULTI)
    return {
        "right": share(sum(arm.right.values()), len(every)),
        "by_type": by_type(arm, items),
        "multi_part": share(sum(arm.right[k] for k in multi), len(multi)),
        "searches": search_report(arm, cap),
        "bridges_without_postcode_passage": bridges_without_postcode_passage(arm, items),
        "tokens_per_question": per_question(arm, every),
        "judge_tokens_per_question": {
            "input": round(arm.judge.input / len(every)),
            "output": round(arm.judge.output / len(every)),
        },
    }


def write_json(path: Path, data: Any) -> None:
    path.write_bytes((json.dumps(data, indent=1) + "\n").encode("utf-8"))


def load_arms(items: Mapping[str, Item]) -> dict[str, Arm]:
    return {
        "pipeline": load_pipeline(items),
        "agent": load_agent(items, "agent"),
        "agent-capped": load_agent(items, "agent-capped"),
    }


def main() -> None:
    items = load_items()
    arms = load_arms(items)
    ratios = cost_ratios(arms, items, model_prices(MAIN_CHECKOUT / "prices.local.yaml"))
    report = {name: arm_report(arm, items, CAPS.get(name)) for name, arm in arms.items()}
    if ratios is not None:
        for name in report:
            report[name]["cost_to_pipeline"] = ratios[name]
    analysis = {"reference": REFERENCE, "questions": len(items), "arms": report}
    analysis["tests"] = tests(arms, items)
    write_json(RESULTS / "analysis.json", analysis)
    result = claims(analysis, ratios)
    write_json(RESULTS / "claims.json", result)
    for claim in result:
        print(f"{claim['id']} {'Held' if claim['held'] else 'Failed'}: {claim['title']}")


if __name__ == "__main__":
    main()
