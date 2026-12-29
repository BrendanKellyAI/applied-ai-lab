"""Every Season 6 calculation, as plain dictionaries ready to be written as JSON.

Inputs: the usage table, the dated rates, Halvard's invented assumptions, and results earlier
seasons committed. Nothing here calls a model.
"""

import json
from collections.abc import Mapping
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any, Literal

from lab.economics import routing
from lab.economics.assumptions import ASSUMPTIONS_FILE, Assumptions, load_assumptions
from lab.economics.business_case import Measured, decide, month, ownership
from lab.economics.cache_gap import complete_pair
from lab.economics.export import LEADERBOARD, MODEL_CHANGE, TRIAGE_MESSAGES
from lab.economics.forecast import FORECASTS_FILE, budget_range, load_forecasts, spread
from lab.economics.hosting import Host, break_even_messages
from lab.economics.rates import RATES_FILE, Cost, Rates, load_rates
from lab.economics.unit_cost import (
    Outcomes,
    agent_unit_cost,
    break_even_cost_of_wrong,
    by_hand_unit_cost,
    people_minutes,
)
from lab.economics.usage import USAGE_FILE, Usage, load_usage
from lab.rag.compare import handled
from lab.rag.log import ItemLog, read_log
from lab.scoring import wilson_interval

SYSTEM_ARMS = {
    "triage": "triage/definitions",
    "drafts": "drafts/gpt-6-luna",
    "warranty": "warranty/agent-rules",
}
AGENT_RESULTS = {
    "warranty/pipeline": ("s5-e1-agents-or-pipelines", "pipeline"),
    "warranty/agent": ("s5-e1-agents-or-pipelines", "agent"),
    "warranty/agent-rules": ("s5-e11-human-in-the-loop", "ask-by-policy"),
    "warranty/ask-every": ("s5-e11-human-in-the-loop", "ask-every"),
    "warranty/never-ask": ("s5-e11-human-in-the-loop", "never-ask"),
}
TRIAGE_ANALYSIS = "episodes/s4-e2-instructions-first/results/analysis-task-a-test.json"
TUNED_JOB = "episodes/s4-e5-does-fine-tuning-beat-a-good-prompt/results/e5-tuned-short/job.json"
Bound = Literal["low", "high"]
E2_RUN = "episodes/s6-e2-prompt-caching/results/run"
E2_MODEL = "gpt-6-luna"
WRONG_COSTS = (0, 15, 30, 75, 150)


@dataclass(frozen=True)
class Inputs:
    root: Path
    rates: Rates
    assumptions: Assumptions
    usage: Mapping[str, tuple[Usage, ...]]

    def per_item(self, arm: str) -> Cost:
        """US dollars of model calls for each item of an arm."""
        rows = self.usage[arm]
        return self.rates.cost(rows).scaled(1 / rows[0].items)


def load_inputs(
    root: Path = Path("."), rates: Path | None = None, assumptions: Path | None = None
) -> Inputs:
    return Inputs(
        root=root,
        rates=load_rates(rates or root / RATES_FILE),
        assumptions=load_assumptions(assumptions or root / ASSUMPTIONS_FILE),
        usage=load_usage(root / USAGE_FILE),
    )


def _json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def _range(cost: Cost, factor: float = 1.0) -> list[float]:
    return [round(cost.low * factor, 5), round(cost.high * factor, 5)]


def warranty_outcomes(root: Path) -> dict[str, Outcomes]:
    found = {}
    for arm, (episode, name) in AGENT_RESULTS.items():
        results = root / "episodes" / episode / "results"
        a = _json(results / "analysis.json")["arms"][name]
        scores = (results / "config" / name / "scores.jsonl").read_text(encoding="utf-8")
        rightly = sum(
            row["resolved"]
            and any(x["got"] == x["expected"] == "escalate" for x in row["appliances"])
            for row in map(json.loads, scores.splitlines())
        )
        found[arm] = Outcomes(
            cases=a["cases"],
            resolved=a["resolved"]["resolved"],
            handed_over=a["unresolved"]["escalated_instead"],
            handed_over_rightly=rightly,
            acted_wrongly=a["unresolved"]["acted_wrongly"],
            approvals=a["safety"]["approvals_requested"],
        )
    return found


def library_logs(root: Path, folder: Path) -> list[ItemLog]:
    return read_log(root / folder / "log.jsonl")


def measured(i: Inputs) -> Measured:
    """The upper end of each recorded cost, so no case rests on the kinder reading."""
    logs = library_logs(i.root, LEADERBOARD / "gpt-6-luna")
    return Measured(
        model_usd={system: i.per_item(arm).high for system, arm in SYSTEM_ARMS.items()},
        triage_wrong=1 - triage_right(i.root) / TRIAGE_MESSAGES,
        drafts_right=sum(map(handled, logs)) / len(logs),
        warranty=warranty_outcomes(i.root)["warranty/agent-rules"],
    )


def triage_right(root: Path) -> int:
    arms = _json(root / TRIAGE_ANALYSIS)["arms"]
    return int(arms["e2-definitions"]["fully_right"]["count"])


def e1_token_pricing(i: Inputs) -> dict[str, Any]:
    arms = ["triage/one-line", "triage/unsure", "drafts/gpt-6-luna", "warranty/agent-rules"]
    bills = {}
    for arm in arms:
        rows = i.usage[arm]
        lines: dict[str, Cost] = {}
        for row in rows:
            for name, cost in i.rates.lines(row).items():
                lines[name] = lines.get(name, Cost(0, 0)) + cost
        total = i.rates.cost(rows)
        tokens = {
            "input": sum(r.fresh_tokens for r in rows),
            "cached_input": sum(r.cached_tokens for r in rows),
            "output": sum(r.output_tokens for r in rows),
        }
        everything = sum(tokens.values())
        bills[arm] = {
            "usd_per_1000": _range(total, 1000 / rows[0].items),
            "share_of_tokens": {k: round(v / everything, 3) for k, v in tokens.items()},
            "share_of_cost": {k: round(c.high / total.high, 3) for k, c in lines.items()},
        }
    reasoning = {}
    for model in ("gpt-5.6-terra", "claude-sonnet-5", "gemini-3.6-flash"):
        low, high = (i.per_item(f"reasoning/{model}/{mode}").high for mode in ("lowest", "high"))
        rows = i.usage[f"reasoning/{model}/high"]
        reasoning[model] = {
            "high_over_lowest": round(high / low, 2),
            "reasoning_share_of_output_at_high": round(
                rows[0].reasoning_tokens / rows[0].output_tokens, 3
            ),
        }
    return {"bills": bills, "reasoning": reasoning, "batch_share": i.rates.batch_share_of_price}


def _call_cost(i: Inputs, model: str, call: dict[str, Any]) -> float:
    """One E2 call at list price. Exact, because its cache writes were recorded."""
    usage = Usage(
        arm="e2",
        stage="call",
        model=model,
        items=1,
        calls=1,
        input_tokens=call["input_tokens"],
        cached_tokens=call["cached_tokens"] or 0,
        long_fresh_tokens=0,
        written_tokens=call["written_tokens"] or 0,
        output_tokens=call["output_tokens"],
        reasoning_tokens=0,
        source=E2_RUN,
    )
    return i.rates.cost(usage).high


def e2_gap_costs(i: Inputs) -> dict[str, Any] | None:
    """What the second prompt cost against the first, at each gap. None before the run."""
    folder = i.root / E2_RUN
    if not (folder / "analysis.json").exists():
        return None
    analysis = _json(folder / "analysis.json")
    lines = (folder / "pairs.jsonl").read_text(encoding="utf-8").splitlines()
    rows = [r for r in map(json.loads, lines) if complete_pair(r)]
    gaps = {}
    for gap, found in analysis["gaps"].items():
        mine = [r for r in rows if f"{r['gap_minutes']:g}" == gap]
        first, second = (
            sum(_call_cost(i, E2_MODEL, r[which]) for r in mine) for which in ("first", "second")
        )
        gaps[gap] = {**found, "second_cost_to_first": round(second / first, 3)}
    spent = sum(_call_cost(i, E2_MODEL, r[w]) for r in rows for w in ("first", "second"))
    return {"claim_held": analysis["claim_held"], "usd_spent": round(spent, 4), "gaps": gaps}


def e2_caching(i: Inputs) -> dict[str, Any]:
    return {"back_to_back": e2_recorded(i), "after_a_gap": e2_gap_costs(i)}


def e2_recorded(i: Inputs) -> dict[str, Any]:
    """Season 4's triage prompts, as billed when the calls ran back to back."""
    base = i.per_item("triage/definitions")
    out = {}
    for arm in ("one-line", "definitions", "unsure", "8-examples", "32-examples"):
        row = i.usage[f"triage/{arm}"][0]
        out[arm] = {
            "tokens_a_message": round(row.input_tokens / row.items),
            "cached_share": round(row.cached_tokens / row.input_tokens, 3),
            "usd_per_1000": _range(i.per_item(f"triage/{arm}"), 1000),
            "cost_to_definitions": round(i.per_item(f"triage/{arm}").middle / base.middle, 2),
        }
    return out


def e3_unit_costs(i: Inputs) -> dict[str, Any]:
    v = i.assumptions.values()
    arms = {
        arm: agent_unit_cost(o, i.per_item(arm).high, v).as_dict()
        | {"minutes_a_case": round(people_minutes(o, v), 2)}
        for arm, o in warranty_outcomes(i.root).items()
    }
    return {"currency": i.assumptions.currency, "by_hand": by_hand_unit_cost(v).as_dict(), **arms}


def e4_cost_of_errors(i: Inputs) -> dict[str, Any]:
    v = i.assumptions.values()
    o = warranty_outcomes(i.root)
    usd = {arm: i.per_item(arm).high for arm in o}
    totals = {
        arm: {
            str(c): round(
                agent_unit_cost(o[arm], usd[arm], {**v, "warranty.cost_of_wrong": c}).total, 3
            )
            for c in WRONG_COSTS
        }
        for arm in o
    }

    def even(a: str, b: str) -> float | None:
        found = break_even_cost_of_wrong(o[a], usd[a], o[b], usd[b], v)
        return None if found is None else round(found, 2)

    return {
        "total_by_cost_of_wrong": totals,
        "break_even_cost_of_wrong": {
            "pipeline_and_agent": even("warranty/pipeline", "warranty/agent"),
            "pipeline_and_agent_rules": even("warranty/pipeline", "warranty/agent-rules"),
        },
        "outcomes": {arm: vars(x) for arm, x in o.items()},
    }


def e5_forecasts(i: Inputs) -> dict[str, Any]:
    runs = load_forecasts(i.root / FORECASTS_FILE)
    spreads = {b: spread(runs, b) for b in ("dry_run", "earlier_run", "own_pilot")}
    v, m = i.assumptions.values(), measured(i)
    bills = {}
    for system in SYSTEM_ARMS:
        expected = month(system, v, m).model
        bills[system] = {
            "expected": round(expected, 2),
            **{b: [round(x, 2) for x in budget_range(expected, s)] for b, s in spreads.items()},
        }
    return {
        "actual_over_estimate": {
            b: {k: round(x, 2) if k != "runs" else x for k, x in vars(s).items()}
            for b, s in spreads.items()
        },
        "runs": [{"run": r.run, "basis": r.basis, "ratio": round(r.ratio, 2)} for r in runs],
        "model_bill_a_month": bills,
    }


def e6_ownership(i: Inputs) -> dict[str, Any]:
    m = measured(i)
    out = {}
    for system in SYSTEM_ARMS:
        lines = ownership(system, i.assumptions, m)
        out[system] = {
            "lines": {k: round(x) for k, x in lines.items()},
            "model_calls_share": round(lines["model_calls"] / lines["total"], 4),
        }
    return {"years": i.assumptions.years, "currency": i.assumptions.currency, "systems": out}


def _answers(i: Inputs, model: str, bound: Bound) -> dict[str, routing.Answer]:
    folder = f"drafts/{model}"
    name = next(r.model for r in i.usage[folder] if r.stage == "answer")
    found = {}
    for log in library_logs(i.root, LEADERBOARD / model):
        usd = 0.0
        if log.answer is not None:
            # The recorded calls read nothing from the cache (season6/usage.json).
            fresh = log.answer.input_tokens
            call = Usage(
                arm=folder,
                stage="answer",
                model=name,
                items=1,
                calls=1,
                input_tokens=fresh,
                cached_tokens=0,
                long_fresh_tokens=fresh if fresh >= i.rates.caching.minimum_tokens else 0,
                output_tokens=log.answer.output_tokens,
                reasoning_tokens=0,
                source="log.jsonl",
            )
            usd = getattr(i.rates.cost(call), bound)
        declined = bool(log.verdict and log.verdict.declined)
        found[log.item_id] = routing.Answer(handled(log), declined, usd)
    return found


def _routes(i: Inputs, model: str, bound: Bound) -> dict[str, tuple[routing.Routed, float]]:
    """Each way of using the dearer model, and its answer cost against the cheap model's."""
    cheap, dear = _answers(i, "gpt-6-luna", bound), _answers(i, model, bound)
    base = routing.only(cheap).usd
    found = {
        "dear_only": routing.only(dear),
        "when_cheap_declines": routing.replay(
            cheap, dear, routing.when_cheap_declines, call_cheap_first=True
        ),
        "perfect": routing.replay(cheap, dear, routing.perfect, call_cheap_first=False),
    }
    return {name: (r, r.usd / base) for name, r in found.items()}


def e7_routing(i: Inputs) -> dict[str, Any]:
    base = routing.only(_answers(i, "gpt-6-luna", "low"))
    out = {}
    for model in ("gpt-6-1-sol", "claude-sonnet-5-5", "claude-opus-5-5"):
        low, high = _routes(i, model, "low"), _routes(i, model, "high")
        out[model] = {
            name: {
                "right": routed.right,
                "answer_cost_to_cheap": sorted([round(ratio, 1), round(high[name][1], 1)]),
                "sent_to_dear": routed.escalated,
            }
            for name, (routed, ratio) in low.items()
        }
    return {"questions": 520, "cheap_only": {"right": base.right}, "routes": out}


def e8_self_hosting(i: Inputs) -> dict[str, Any]:
    job = _json(i.root / TUNED_JOB)
    seconds = next(
        a["result"]["predictions"]["test"]["seconds"]
        for a in reversed(job["attempts"])
        if a["status"] == "succeeded"
    )
    host = Host(i.rates.gpu.per_hour, seconds / TRIAGE_MESSAGES * 1000)
    v = i.assumptions.values()
    volume = v["triage.volume"]
    api = {arm: i.per_item(f"triage/{arm}").high for arm in ("definitions", "unsure")}
    even = {arm: break_even_messages(host, usd) for arm, usd in api.items()}
    return {
        "seconds_per_1000": round(host.seconds_per_1000, 1),
        "halvard_messages_a_month": volume,
        "capacity_a_month": round(host.capacity),
        "always_on_usd": round(host.always_on, 2),
        "rented_by_the_hour_usd": round(host.by_the_hour(volume), 2),
        "api_usd": {arm: round(usd * volume, 2) for arm, usd in api.items()},
        "break_even_messages": {a: None if x is None else round(x) for a, x in even.items()},
        "break_even_over_halvard": {
            a: None if x is None else round(x / volume) for a, x in even.items()
        },
        "one_upkeep_day_gbp": v["shared.day_rate"],
    }


def _contacts_to_pay(one_off: float, saving_each: float) -> int | None:
    """Contacts a month at which a switch pays back in a year; None if it saves nothing."""
    return round(one_off / 12 / saving_each) if saving_each > 0 else None


def e9_switching(i: Inputs) -> dict[str, Any]:
    v = i.assumptions.values()
    fx, contacts = v["shared.gbp_per_usd"], v["drafts.volume"] * v["drafts.adoption"]
    one_off = v["drafts.days_per_model_change"] * v["shared.day_rate"]
    today = i.per_item("drafts/gpt-6-luna").high
    changes = _json(i.root / MODEL_CHANGE / "analysis.json")
    arms = {
        "gpt-5.6-luna": ("drafts/version-before", "version"),
        "claude-haiku-5-5": ("drafts/claude-haiku-5-5", "provider"),
        "gemini-3.5-flash-lite": ("drafts/gemini-3-5-flash-lite", "provider-google"),
    }
    out = {}
    for model, (arm, name) in arms.items():
        usd = i.per_item(arm).high
        saving = (today - usd) * fx
        out[model] = {
            "right": changes["measures"][name]["handled"]["count"],
            "bill_to_today": round(usd / today, 2),
            "bill_a_month": round(usd * contacts * fx, 2),
            "saving_a_month_by_moving": round(saving * contacts, 2),
            "contacts_a_month_for_moving_to_pay_in_a_year": _contacts_to_pay(one_off, saving),
            "contacts_a_month_for_moving_back_to_pay_in_a_year": _contacts_to_pay(one_off, -saving),
        }
    announced = {
        c.model: {
            "from": c.starts.isoformat(),
            "input_x": round(c.input / i.rates.rate(c.model).input, 2),
            "output_x": round(c.output / i.rates.rate(c.model).output, 2),
        }
        for c in i.rates.announced
    }
    return {
        "today": {"model": "gpt-6-luna", "bill_a_month": round(today * contacts * fx, 2)},
        "one_switch_costs": one_off,
        "contacts_a_month": contacts,
        "models": out,
        "announced_changes": announced,
    }


def e10_fair_prices(i: Inputs) -> dict[str, Any]:
    """What a vendor could charge and still match building it: per task and per finished task."""
    m, a = measured(i), i.assumptions
    v = a.values()
    right = {
        "triage": 1 - m.triage_wrong,
        "drafts": m.drafts_right,
        "warranty": m.warranty.resolved / m.warranty.cases,
    }
    out = {}
    for system in SYSTEM_ARMS:
        months = a.years * 12
        handled_a_month = v[f"{system}.volume"] * v[f"{system}.adoption"]
        a_month = ownership(system, a, m)["total"] / months
        out[system] = {
            "own_cost_a_month": round(a_month),
            "per_task": round(a_month / handled_a_month, 3),
            "per_finished_task": round(a_month / handled_a_month / right[system], 3),
            "model_calls_per_task": round(m.model_usd[system] * v["shared.gbp_per_usd"], 5),
        }
    return {"currency": a.currency, "systems": out}


def e11_business_case(i: Inputs) -> dict[str, Any]:
    m = measured(i)
    return {
        "currency": i.assumptions.currency,
        "rule": i.assumptions.funding_rule.model_dump(),
        "systems": {s: decide(s, i.assumptions, m) for s in SYSTEM_ARMS},
        "warranty_errors": warranty_error_check(i, m),
        "warranty_options": warranty_options(i, m),
    }


def warranty_options(i: Inputs, m: Measured) -> dict[str, Any]:
    """The same claims, sheet and rule, for every way Season 5 handled them."""
    out = {}
    for arm, o in warranty_outcomes(i.root).items():
        usd = {**m.model_usd, "warranty": i.per_item(arm).high}
        case = decide("warranty", i.assumptions, replace(m, warranty=o, model_usd=usd))
        kept = ("payback_months", "net_present_value", "share_of_checks_positive", "fund")
        out[arm] = {"wrong_of_236": o.acted_wrongly, "net_a_month": case["month"]["net"]} | {
            k: case[k] for k in kept
        }
    return out


def warranty_error_check(i: Inputs, m: Measured) -> dict[str, Any]:
    """The agent's error rate was measured on 236 cases, so it has a range of its own.

    Reported beside the funding rule, which was fixed before this check was added.
    """
    o = m.warranty
    _, low, high = wilson_interval(o.acted_wrongly, o.cases)

    def case(wrong: float) -> dict[str, Any]:
        changed = replace(m, warranty=replace(o, acted_wrongly=wrong))
        return decide("warranty", i.assumptions, changed)

    def value(wrong: float) -> int:
        return int(case(wrong)["net_present_value"])

    cases = [case(n) for n in range(int(o.acted_wrongly) + 1)]
    pays = [n for n, c in enumerate(cases) if c["net_present_value"] > 0]
    funds = [n for n, c in enumerate(cases) if c["fund"]]
    return {
        "wrong_of_236": o.acted_wrongly,
        "rate": [round(low, 3), round(o.acted_wrongly / o.cases, 3), round(high, 3)],
        "value_at_rate": [value(low * o.cases), value(o.acted_wrongly), value(high * o.cases)],
        "most_wrong_with_positive_value": max(pays, default=None),
        "most_wrong_that_would_be_funded": max(funds, default=None),
    }


EPISODES = {
    "s6-e1-token-pricing": e1_token_pricing,
    "s6-e2-prompt-caching": e2_caching,
    "s6-e3-unit-economics": e3_unit_costs,
    "s6-e4-cost-of-errors": e4_cost_of_errors,
    "s6-e5-cost-forecasting": e5_forecasts,
    "s6-e6-total-cost-of-ownership": e6_ownership,
    "s6-e7-model-routing": e7_routing,
    "s6-e8-self-hosting": e8_self_hosting,
    "s6-e9-switching-costs": e9_switching,
    "s6-e10-vendor-pricing": e10_fair_prices,
    "s6-e11-business-case": e11_business_case,
}


def write_results(i: Inputs, out: Path) -> dict[str, dict[str, Any]]:
    written = {}
    for episode, compute in EPISODES.items():
        data = {"rates_checked": i.rates.checked.isoformat(), **compute(i)}
        path = out / episode / "results" / "results.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(data, indent=1) + "\n", encoding="utf-8", newline="\n")
        written[episode] = data
    return written
