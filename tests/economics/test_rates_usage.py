import json

import pytest

from lab.config import ConfigError
from lab.economics.rates import Cost, Rates, load_rates
from lab.economics.usage import Usage, add_up, agent_turns, load_usage, read_raw, write_usage

RATES = {
    "checked": "2026-12-29",
    "currency": "USD",
    "models": {
        "m": {
            "input": 1,
            "cached_input": 0.1,
            "cache_write": 1.25,
            "output": 10,
            "source": "openai",
        },
        "g": {"input": 1, "cached_input": 0.1, "output": 10, "source": "google"},
    },
    "batch_share_of_price": 0.5,
    "caching": {"minimum_tokens": 1024, "minimum_life_minutes": 30, "automatic": ["openai"]},
    "gpu": {"t4_per_hour": 0.35, "host_per_hour_assumed": 0.2},
    "sources": {"openai": "https://example.test/o", "google": "https://example.test/g"},
}
M = 1_000_000


def usage(**changes):
    base = dict(
        arm="a", stage="answer", model="m", items=1, calls=1, input_tokens=M, cached_tokens=0,
        long_fresh_tokens=0, output_tokens=0, reasoning_tokens=0, source="test",
    )  # fmt: skip
    return Usage(**{**base, **changes})


def result(**changes):
    base = dict(
        provider="openai", model_requested="m", input_tokens=2000, cached_input_tokens=1500,
        output_tokens=50, reasoning_tokens=20, error=None,
    )  # fmt: skip
    return {**base, **changes}


@pytest.fixture
def rates():
    return Rates.model_validate(RATES)


def test_each_kind_of_token_is_billed_at_its_own_rate(rates):
    lines = rates.lines(usage(cached_tokens=M // 2, output_tokens=M, reasoning_tokens=M // 4))

    assert lines["input"].low == pytest.approx(0.5)
    assert lines["cached_input"].low == pytest.approx(0.05)
    assert lines["reasoning"].low == pytest.approx(2.5)
    assert lines["answer"].low == pytest.approx(7.5)


def test_a_cache_write_replaces_the_input_rate_rather_than_adding_to_it(rates):
    cost = rates.cost(usage(long_fresh_tokens=M, written_tokens=M))

    assert cost.low == cost.high == pytest.approx(1.25)


def test_unrecorded_cache_writes_leave_a_range(rates):
    assert rates.cost(usage(long_fresh_tokens=M)) == Cost(1.0, 1.25)


def test_providers_that_do_not_store_unasked_have_no_range(rates):
    assert rates.cost(usage(model="g", long_fresh_tokens=M)) == Cost(1.0, 1.0)


def test_costs_add_scale_and_have_a_middle(rates):
    total = rates.cost([usage(), usage(long_fresh_tokens=M)])

    assert total.scaled(2) == Cost(4.0, 4.5)
    assert total.middle == pytest.approx(2.125)


def test_an_unknown_model_is_refused_not_costed_at_zero(rates):
    with pytest.raises(ConfigError, match="No price for"):
        rates.cost(usage(model="unknown"))


@pytest.mark.parametrize(
    "change",
    [
        {"sources": {"openai": "x"}},
        {
            "announced": [
                {"model": "zz", "from": "2027-01-01", "input": 1, "cached_input": 0, "output": 1}
            ]
        },
    ],
)
def test_rates_without_a_source_or_a_known_model_are_refused(change):
    with pytest.raises(ValueError):
        Rates.model_validate({**RATES, **change})


def test_the_committed_rates_load_and_carry_the_announced_change():
    rates = load_rates()

    assert rates.gpu.per_hour == pytest.approx(0.55)
    assert {c.model for c in rates.announced} == {"gemini-3.6-flash", "gemini-3.8-flash"}


def test_missing_and_broken_rates_files_say_so(tmp_path):
    with pytest.raises(ConfigError, match="does not exist"):
        load_rates(tmp_path / "none.yaml")
    broken = tmp_path / "r.yaml"
    broken.write_text("checked: [", encoding="utf-8")
    with pytest.raises(ConfigError, match="not a valid rates file"):
        load_rates(broken)


def test_usage_adds_up_calls_and_separates_long_prompts():
    row = add_up(
        [result(), result(input_tokens=500, cached_input_tokens=None, reasoning_tokens=None)],
        arm="a", stage="answer", items=2, source="s",
    )  # fmt: skip

    assert (row.calls, row.input_tokens, row.cached_tokens) == (2, 2500, 1500)
    assert (row.long_fresh_tokens, row.fresh_tokens) == (500, 1000)
    assert (row.output_tokens, row.reasoning_tokens) == (100, 20)


def test_anthropic_input_excludes_cached_tokens_so_they_are_added_back():
    row = add_up([result(provider="anthropic")], arm="a", stage="s", items=1, source="s")

    assert row.input_tokens == 3500


def test_recorded_cache_writes_are_kept_and_give_one_exact_cost(rates):
    row = add_up(
        [result(cached_input_tokens=0, cache_write_tokens=2000)],
        arm="a", stage="s", items=1, source="s",
    )  # fmt: skip
    partly = add_up(
        [result(cache_write_tokens=0), result()], arm="a", stage="s", items=1, source="s"
    )

    assert row.written_tokens == 2000
    assert rates.cost(row).low == rates.cost(row).high
    assert partly.written_tokens is None


def test_anthropic_input_excludes_stored_tokens_so_they_are_added_back():
    call = result(
        provider="anthropic", input_tokens=100, cached_input_tokens=0, cache_write_tokens=5000
    )
    row = add_up([call], arm="a", stage="s", items=1, source="s")

    assert (row.input_tokens, row.written_tokens) == (5100, 5000)


def test_two_models_in_one_row_are_refused():
    with pytest.raises(ConfigError, match="expected one model"):
        add_up([result(), result(model_requested="n")], arm="a", stage="s", items=1, source="s")


@pytest.mark.parametrize("change", [{"cached_tokens": 2 * M}, {"long_fresh_tokens": 2 * M}])
def test_a_part_larger_than_its_whole_is_refused(change):
    with pytest.raises(ValueError):
        usage(**change)


def test_raw_logs_keep_the_last_success_of_each_request(tmp_path):
    path = tmp_path / "raw.jsonl"
    rows = [
        {"call_id": "1", "cell": {}, "mode": "x", "result": None},
        {"call_id": "1", "cell": {}, "mode": "x", "result": result(error="boom")},
        {"call_id": "1", "cell": {}, "mode": "x", "result": result(output_tokens=1)},
        {"call_id": "1", "cell": {}, "mode": "x", "result": result(output_tokens=2)},
    ]
    path.write_text("\n".join(json.dumps(r) for r in rows), encoding="utf-8")

    assert [r["output_tokens"] for r in read_raw(path)] == [2]


def test_agent_turns_refuse_to_guess_cached_tokens(tmp_path):
    turns = {"turns": [{"request_hash": "ab1"}]}
    (tmp_path / "runs.jsonl").write_text(json.dumps(turns), encoding="utf-8")
    with pytest.raises(ConfigError, match="1 turns are not in the response cache"):
        agent_turns(tmp_path, tmp_path / "cache")

    entry = tmp_path / "cache" / "openai" / "ab" / "ab1.json"
    entry.parent.mkdir(parents=True)
    entry.write_text(json.dumps({"result": result()}), encoding="utf-8")
    assert agent_turns(tmp_path, tmp_path / "cache") == [result()]


def test_usage_table_round_trips(tmp_path):
    path = tmp_path / "deep" / "usage.json"
    write_usage(path, [usage(arm="b"), usage(stage="z"), usage()])

    assert {k: [u.stage for u in v] for k, v in load_usage(path).items()} == {
        "a": ["answer", "z"],
        "b": ["answer"],
    }


def test_missing_and_broken_usage_tables_say_so(tmp_path):
    with pytest.raises(ConfigError, match="lab economics export"):
        load_usage(tmp_path / "none.json")
    (tmp_path / "u.json").write_text("[{}]", encoding="utf-8")
    with pytest.raises(ConfigError, match="not a valid usage table"):
        load_usage(tmp_path / "u.json")


def test_the_committed_table_holds_counts_only():
    rows = [u for arm in load_usage().values() for u in arm]

    assert len(rows) > 30
    # The usage model forbids extra fields, so nothing else can be in the file.
    assert all(not {"text", "prompt", "answer"} & set(u.model_dump()) for u in rows)
