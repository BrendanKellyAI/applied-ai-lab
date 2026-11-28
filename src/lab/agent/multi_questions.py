"""S5 E5's questions over the Season 2 Halvard library: new multi-part, single-fact and not-found
questions, kept apart from Season 2's own items.

Facts, the pairs a question joins, answers and evidence spans are made in code from the S2
build's seeded fact plan, which rebuilds from `datasets/halvard/config.yaml` with no calls. A
model writes only each question's wording, with S2's prompts, and S2's code checks reject a
question that gives the answer away, misses a name, or names another product.

Types:
  two_part   two public facts from different documents, a pair no S2 item joins.
  bridge     a postcode area, then that area's region's terms in another policy: two lookups,
             the second depending on the first. No S2 bridge uses the same region fact.
  single     one public fact no S2 item asks about.
  not_found  a bridge from a postcode area no region covers: the library cannot answer it.
"""

import random
import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from functools import cache
from pathlib import Path

from lab.rag.build_corpus.allocate import ItemPlan
from lab.rag.build_corpus.build import blueprint
from lab.rag.build_corpus.catalogue import CorpusConfig, load_corpus_config
from lab.rag.build_corpus.facts import Fact
from lab.rag.build_corpus.generate import Task
from lab.rag.build_corpus.questions import check_question, clean, question_tasks, subject
from lab.rag.build_corpus.v1 import load_v1
from lab.rag.corpus import Document, Item, Span, load_library
from lab.rag.index import words

REPO = Path(__file__).resolve().parents[3]
CORPUS = REPO / "datasets" / "halvard"
SEED = 20261128
PUBLIC_SCOPES = ("general", "product", "plan", "region")
# UK postcode areas in no region's list: a question about one cannot be answered.
UNSERVED_AREAS = ("PL", "EX", "TR", "OX", "RG", "SO", "PO", "NR", "IP", "CB", "LN", "HU")
NEAR_DUPLICATE = 0.6
# Amendment 1: S2's two-part prompt asks for a question "that needs both facts", and the S5
# generator answered it by linking the facts (a difference, a total, one timed by the other),
# which the reference answer, the two facts, does not give. E5 asks for two plain parts.
TWO_PART = (
    "Here are two facts from Halvard Home's documents:\n"
    '"{fact}"\n'
    '"{fact_b}"\n'
    'Write one question a customer would ask in two parts joined by "and": the first part '
    "asks what the first fact answers, about {entity}; the second asks what the second fact "
    "answers, about {entity_b}. Do not compare, add up or link the two parts. Do not include "
    "either answer. Use everyday words. Reply with the question only."
)
LINKED = re.compile(
    r"\b(compare[ds]?|comparison|difference|differ|total|combined|altogether|whether|"
    r"(more|less|longer|shorter|sooner|later) than)\b",
    re.IGNORECASE,
)
NOT_FOUND_ANSWER = "The documents do not say which service team covers that postcode area."
COUNTS = {
    "test": {"two_part": 40, "bridge": 40, "not_found": 20, "single": 30},
    "dev": {"two_part": 10, "bridge": 10, "not_found": 5, "single": 6},
}
CODES = {"two_part": "TWOPART", "bridge": "BRIDGE", "not_found": "NOTFOUND", "single": "SINGLE"}


@dataclass(frozen=True)
class S2:
    config: CorpusConfig
    facts: Mapping[str, Fact]
    items: tuple[ItemPlan, ...]
    current: Mapping[str, Document]
    questions: tuple[str, ...]


@cache
def season2() -> S2:
    """The S2 fact plan and allocation, rebuilt with no calls, and the current documents."""
    config = load_corpus_config(CORPUS / "config.yaml")
    plan = blueprint(config, load_v1(CORPUS / "v1"))
    library = load_library(CORPUS)
    current: dict[str, Document] = {}
    for document in library.documents:
        if document.status == "current" and document.access == "public":
            current[document.doc_id] = document
    return S2(
        config=config,
        facts=plan.plan.by_id(),
        items=plan.allocation.items,
        current=current,
        questions=tuple(i.question for i in (*library.test, *library.dev)),
    )


def _public(s2: S2) -> list[Fact]:
    return [f for f in s2.facts.values() if f.scope in PUBLIC_SCOPES and f.doc_id in s2.current]


def plan_items(s2: S2, seed: int = SEED) -> list[ItemPlan]:
    """Every E5 item plan, test first, in a fixed order from the seed."""
    rng = random.Random(seed)
    asked = {f for item in s2.items for f in item.facts}
    pairs = {frozenset(i.facts) for i in s2.items if i.type == "two_part"}
    bridged = {(i.area, i.facts[1]) for i in s2.items if i.type == "bridge"}
    public = _public(s2)
    singles = [f for f in public if f.id not in asked]
    region_facts = [f for f in public if f.scope == "region" and f.doc_id != "POL-SER"]
    bridges = _bridges(rng, s2, region_facts, bridged)
    rng.shuffle(singles)
    plans: list[ItemPlan] = []
    for split in ("test", "dev"):
        counts = COUNTS[split]
        for n in range(counts["two_part"]):
            first, second = _pair(rng, public, pairs)
            pairs.add(frozenset((first.id, second.id)))
            plans.append(_plan("two_part", split, n, facts=(first.id, second.id)))
        for n in range(counts["bridge"]):
            fact, area = bridges.pop()
            postcode = f"postcodes:{fact.entity}"
            plans.append(_plan("bridge", split, n, facts=(postcode, fact.id), area=area))
        for n in range(counts["not_found"]):
            fact = rng.choice(region_facts)
            area = UNSERVED_AREAS[n % len(UNSERVED_AREAS)]
            plans.append(_plan("not_found", split, n, facts=("", fact.id), area=area))
        for n in range(counts["single"]):
            plans.append(_plan("single", split, n, facts=(singles.pop().id,)))
    return plans


def _bridges(
    rng: random.Random, s2: S2, region_facts: Sequence[Fact], taken: set
) -> list[tuple[Fact, str]]:
    """(region fact, postcode area) pairs no S2 bridge uses, popped from the end: up to two areas
    per fact, every fact's first area before any fact's second, facts S2 never bridged first."""
    used = {fact for _, fact in taken}
    rounds: list[list[tuple[Fact, str]]] = [[], []]
    for fact in region_facts:
        areas = [a for a in s2.config.regions[fact.entity] if (a, fact.id) not in taken]
        for round_, area in zip(rounds, rng.sample(areas, len(areas)), strict=False):
            round_.append((fact, area))
    ordered = []
    for round_ in rounds:
        rng.shuffle(round_)
        ordered += sorted(round_, key=lambda pair: pair[0].id in used)
    return ordered[::-1]


def _pair(rng: random.Random, public: Sequence[Fact], taken: set) -> tuple[Fact, Fact]:
    while True:
        first, second = rng.sample(list(public), 2)
        if first.doc_id != second.doc_id and frozenset((first.id, second.id)) not in taken:
            return first, second


def _plan(kind: str, split: str, n: int, **fields) -> ItemPlan:
    prefix = "E5-" if split == "test" else "E5-DEV-"
    return ItemPlan(id=f"{prefix}{CODES[kind]}-{n:03d}", type=kind, split=split, **fields)


def _as_s2(plan: ItemPlan) -> ItemPlan:
    """The S2 type whose prompt and check the plan uses."""
    if plan.type == "not_found":
        return plan.model_copy(update={"type": "bridge"})
    if plan.type == "single":
        return plan.model_copy(update={"type": "policy_single"})
    return plan


def tasks(s2: S2, plans: Sequence[ItemPlan]) -> list[Task]:
    """S2's prompts, except two-part questions, which use E5's own (Amendment 1)."""
    out = []
    s2_tasks = question_tasks(s2.config, [_as_s2(p) for p in plans], s2.facts)
    for plan, task in zip(plans, s2_tasks, strict=True):
        if plan.type == "two_part":
            a, b = (s2.facts[f] for f in plan.facts)
            prompt = TWO_PART.format(
                fact=a.named, fact_b=b.named, entity=subject(a), entity_b=subject(b)
            )
            task = task.model_copy(update={"prompt": prompt})
        out.append(task)
    return out


def check(s2: S2, plans: Mapping[str, ItemPlan], task_id: str, text: str) -> str | None:
    """S2's checks, then E5's own: no near-duplicate of an S2 question."""
    problem = check_question(s2.config, _as_s2(plans[task_id]), s2.facts, task_id, text)
    if problem:
        return problem
    question = clean(text)
    if plans[task_id].type == "two_part":
        linked = LINKED.search(question)
        if linked or " and " not in question:
            return (
                'Ask two separate things joined by "and": one for each fact. Do not compare, '
                "add up or link them."
            )
    if any(similarity(question, other) >= NEAR_DUPLICATE for other in s2.questions):
        return "It is too close to a question already asked. Word it differently."
    return None


def similarity(a: str, b: str) -> float:
    """Word overlap (Jaccard) between two questions."""
    left, right = set(words(a)), set(words(b))
    return len(left & right) / max(1, len(left | right))


def span(s2: S2, fact: Fact) -> Span:
    document = s2.current[fact.doc_id]
    sentence = fact.named if fact.named in document.body else fact.bare or fact.named
    start = document.body.index(sentence)
    return Span(
        doc_id=fact.doc_id, version=document.version, start=start, end=start + len(sentence)
    )


def item(s2: S2, plan: ItemPlan, question: str) -> Item:
    """The finished item: the question as written, the answer and spans from the facts."""
    if plan.type == "not_found":
        return Item(
            id=plan.id,
            type="not_found",
            asker="public",
            question=question,
            answerable=False,
            unanswerable_reason="absent_topic",
            answer=NOT_FOUND_ANSWER,
        )
    chosen = [s2.facts[f] for f in plan.facts]
    return Item(
        id=plan.id,
        type=plan.type,
        asker="public",
        question=question,
        answerable=True,
        evidence=tuple(span(s2, f) for f in chosen),
        answer=" ".join(f.named for f in chosen),
        key_values=tuple(f.value for f in chosen if f.scope != "postcode"),
    )


def unserved(area: str, s2: S2) -> bool:
    served = {a for areas in s2.config.regions.values() for a in areas}
    return area not in served and not re.search(rf"\b{area}\b", " ".join(s2.config.regions))
