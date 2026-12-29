import json
import threading
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace

import pytest
from typer.testing import CliRunner

from lab.cli import app
from lab.config import ConfigError
from lab.economics import gap_run
from lab.economics.cache_gap import (
    Clock,
    GapPlan,
    InlineExecutor,
    RunFolder,
    analyse,
    build_pairs,
    check_allowed,
    highest_cost,
    run_pairs,
)
from lab.economics.cli import GAP_CONFIG, TASKS
from lab.economics.rates import RATES_FILE, load_rates
from lab.economics.usage import CACHE_MINIMUM
from lab.providers.base import ServerError
from lab.providers.mock import MockProvider
from lab.providers.registry import AvailableProviders

PLAN = GapPlan(
    experiment="t", provider="openai", model="gpt-6-luna", gaps_minutes=(1, 40), pairs_per_gap=2,
    max_output_tokens=10, max_concurrency=1, max_late_minutes=1,
    claimed_gaps_minutes=(1,), claimed_hit_rate=0.9,
)  # fmt: skip
MESSAGES = [f"message {n}" for n in range(8)]


@pytest.fixture
def pairs():
    return build_pairs(PLAN, "rules " * 1200, MESSAGES, "run")


@pytest.fixture
def clock():
    return gap_run._FakeTime()


def run(pairs, clock, provider):
    return run_pairs(pairs, provider, InlineExecutor(), Clock(clock.now, clock.sleep))


def test_pairs_never_share_a_prefix_and_repeat_only_the_shared_part(pairs):
    assert len({p.first.system for p in pairs}) == 4
    assert all(p.first.system == p.second.system for p in pairs)
    assert len({r.prompt for p in pairs for r in (p.first, p.second)}) == 8
    assert [p.gap_minutes for p in pairs] == [1, 40, 1, 40]
    # Different from the first words, so nothing before the reference can be shared.
    assert all(p.first.system.startswith(f"Desk reference {p.id}") for p in pairs)


def test_too_few_messages_are_refused():
    with pytest.raises(ConfigError, match="need 8 messages"):
        build_pairs(PLAN, "x", MESSAGES[:3], "run")


def test_each_second_prompt_waits_for_its_own_gap(pairs, clock):
    rows = run(pairs, clock, gap_run._RememberingMock(clock, 30))
    found = analyse(rows, PLAN)

    assert [r["waited_minutes"] for r in rows] == [1, 40, 1, 40]
    assert found["valid"] and found["claim_held"]
    assert [g["read_from_cache"] for g in found["gaps"].values()] == [2, 0]


def test_the_claim_fails_when_the_cache_forgets_early(pairs, clock):
    rows = run(pairs, clock, gap_run._RememberingMock(clock, 0.5))

    assert analyse(rows, PLAN)["claim_held"] is False


def test_a_failed_call_is_recorded_not_retried_and_voids_a_short_run(pairs, clock):
    provider = MockProvider(failures={"message 0": [ServerError("down")]})
    rows = run(pairs, clock, provider)
    found = analyse(rows, PLAN)

    assert rows[0]["first"] == {"error": "ServerError"}
    assert rows[0]["second"] is None
    assert len(provider.calls) == 7
    assert found["pairs_complete"] == 3
    assert (found["valid"], found["claim_held"]) == (False, None)


def test_a_first_prompt_already_cached_voids_the_run(pairs, clock):
    rows = run(pairs, clock, gap_run._RememberingMock(clock, 30))
    warm = {**rows[0], "first": {**rows[0]["first"], "cached_tokens": CACHE_MINIMUM}}

    assert analyse([warm, *rows[1:]], PLAN)["valid"] is False


def test_highest_cost_assumes_nothing_is_cached(pairs):
    found = highest_cost(pairs, PLAN, load_rates(), lambda text: len(text.split()))

    assert found["calls"] == 8
    expected = (found["input_tokens"] * 0.125 + 80 * 0.5) / 1e6
    assert found["usd_at_most"] == pytest.approx(expected, abs=1e-4)
    with pytest.raises(ConfigError, match="caching needs 1024"):
        highest_cost(pairs, PLAN, load_rates(), lambda text: 10)


def test_no_budget_or_too_small_a_budget_stops_the_run():
    check_allowed(0.1, 0.1, "t")
    with pytest.raises(ConfigError, match="set budgets.t"):
        check_allowed(None, 0.1, "t")
    with pytest.raises(ConfigError, match="over the budget"):
        check_allowed(0.05, 0.1, "t")


def test_calls_run_on_a_real_pool_too(pairs):
    quick = [replace(p, gap_minutes=0.0005 * n) for n, p in enumerate(pairs)]
    rows = run_pairs(quick, MockProvider(), ThreadPoolExecutor(max_workers=2))

    assert [r["pair"] for r in rows] == [p.id for p in pairs]
    assert all(
        r["waited_minutes"] >= round(p.gap_minutes, 2) for r, p in zip(rows, quick, strict=True)
    )


def test_an_unexpected_error_stops_the_run_rather_than_being_hidden(pairs, clock):
    with pytest.raises(RuntimeError):
        run(pairs, clock, MockProvider(failures={"message 0": [RuntimeError("bug")]}))


@pytest.fixture
def cheap_count(monkeypatch):
    monkeypatch.setattr(gap_run, "default_token_counter", lambda: lambda text: len(text) // 4)


def test_a_live_run_needs_a_budget_before_it_reads_any_key(tmp_path, cheap_count):
    config = tmp_path / "config.yaml"
    config.write_text(GAP_CONFIG.read_text(encoding="utf-8"), encoding="utf-8")
    prices, env = tmp_path / "prices.yaml", tmp_path / ".env"
    args = ["economics", "cache-gap", "--live", "--prices", str(prices), "--env-file", str(env)]
    shown = CliRunner().invoke(app, [*args, "--config", str(config)])

    assert shown.exit_code == 1
    assert "Refusing: set budgets.s6-e2-prompt-caching" in shown.output


def test_a_live_run_needs_a_key_and_never_overwrites(tmp_path, cheap_count, monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    config = tmp_path / "config.yaml"
    config.write_text(GAP_CONFIG.read_text(encoding="utf-8"), encoding="utf-8")
    prices = tmp_path / "prices.yaml"
    prices.write_text("budgets: {s6-e2-prompt-caching: 1}", encoding="utf-8")
    args = (config, TASKS, RATES_FILE, prices, tmp_path / ".env")
    with pytest.raises(ConfigError, match="Missing API keys"):
        gap_run.run_live(*args)

    (tmp_path / "results" / "run").mkdir(parents=True)
    (tmp_path / "results" / "run" / "calls.jsonl").write_text("{}", encoding="utf-8")
    with pytest.raises(ConfigError, match="already holds a run"):
        gap_run.run_live(*args)


def test_the_registered_design_rehearses_without_a_call():
    shown = CliRunner().invoke(app, ["economics", "cache-gap", "--dry-run"])
    found = json.loads(shown.output)

    assert found["pairs_complete"] == 160
    assert found["claim_held"] is True
    assert found["gaps"]["35"]["read_from_cache"] == 0


def test_dry_run_and_live_together_are_refused():
    shown = CliRunner().invoke(app, ["economics", "cache-gap", "--dry-run", "--live"])

    assert shown.exit_code == 2


def test_missing_and_broken_designs_are_refused(tmp_path):
    with pytest.raises(ConfigError, match="does not exist"):
        gap_run.load_plan(tmp_path / "none.yaml")
    (tmp_path / "c.yaml").write_text("experiment: t", encoding="utf-8")
    with pytest.raises(ConfigError, match="not a valid design"):
        gap_run.load_plan(tmp_path / "c.yaml")


def test_a_slow_first_call_does_not_hold_up_the_other_pairs(pairs):
    slow, quick = replace(pairs[0], gap_minutes=0), replace(pairs[1], gap_minutes=0)
    release = threading.Event()

    def respond(request):
        if request.prompt == slow.first.prompt:
            assert release.wait(5), "the quick pair was held up"
        if request.prompt == quick.second.prompt:
            release.set()
        return "ok"

    rows = run_pairs([slow, quick], MockProvider(respond=respond), ThreadPoolExecutor(2))

    assert all(r["second"]["error"] is None for r in rows)


def test_a_second_prompt_sent_late_is_left_out_of_its_gap(pairs, clock):
    rows = run(pairs, clock, gap_run._RememberingMock(clock, 30))
    late = {**rows[0], "waited_minutes": 2.5}
    found = analyse([late, *rows[1:]], PLAN)

    assert found["pairs_too_late"] == 1
    assert found["gaps"]["1"]["pairs"] == 1
    assert found["valid"] is False


def test_every_paid_call_is_saved_even_when_the_run_stops(pairs, tmp_path, clock):
    folder = RunFolder(tmp_path / "run")
    provider = MockProvider(failures={"message 4": [RuntimeError("stopped")]})
    with pytest.raises(RuntimeError):
        run_pairs(
            pairs, provider, InlineExecutor(), Clock(clock.now, clock.sleep), folder.save_call
        )
    saved = (tmp_path / "run" / "calls.jsonl").read_text(encoding="utf-8").splitlines()

    assert len(saved) >= 3
    assert json.loads(saved[0])["call"] == "first"
    with pytest.raises(ConfigError, match="already holds a run"):
        RunFolder(tmp_path / "run")


def test_a_claim_about_a_gap_that_is_not_run_is_refused():
    with pytest.raises(ValueError, match="claimed gap"):
        GapPlan.model_validate({**PLAN.model_dump(), "claimed_gaps_minutes": (7,)})


def test_a_whole_live_run_is_saved(tmp_path, cheap_count, monkeypatch):
    raw = GAP_CONFIG.read_text(encoding="utf-8").replace("[1, 10, 25, 35]", "[0.001]")
    raw = raw.replace("[1, 10, 25]", "[0.001]").replace("pairs_per_gap: 40", "pairs_per_gap: 3")
    (tmp_path / "config.yaml").write_text(raw, encoding="utf-8")
    prices = tmp_path / "prices.yaml"
    prices.write_text("budgets: {s6-e2-prompt-caching: 1}", encoding="utf-8")
    mock = AvailableProviders({"openai": MockProvider()}, {})
    monkeypatch.setattr("lab.providers.registry.available_providers", lambda names: mock)

    args = (tmp_path / "config.yaml", TASKS, RATES_FILE, prices, tmp_path / ".env")
    report = gap_run.run_live(*args)

    run_folder = tmp_path / "results" / "run"
    assert report["pairs_complete"] == 3
    assert len((run_folder / "calls.jsonl").read_text(encoding="utf-8").splitlines()) == 6
    assert json.loads((run_folder / "analysis.json").read_text(encoding="utf-8")) == report
