"""The published figures: they match the committed results, and the sources they came from."""

import json
from dataclasses import replace
from pathlib import Path

import pytest
from typer.testing import CliRunner

from lab.cli import app
from lab.economics import charts
from lab.economics.export import LEADERBOARD, TRIAGE, draft_rows, reasoning_rows
from lab.economics.results import (
    EPISODES,
    _call_cost,
    _contacts_to_pay,
    e2_gap_costs,
    warranty_outcomes,
    write_results,
)
from lab.economics.usage import add_up, read_raw

RUN = CliRunner()


@pytest.fixture(scope="module")
def written(inputs, tmp_path_factory):
    out = tmp_path_factory.mktemp("episodes")
    return write_results(inputs, out), out


@pytest.mark.parametrize("episode", EPISODES)
def test_committed_results_are_reproduced(written, episode):
    committed = Path("episodes") / episode / "results" / "results.json"

    assert json.loads(committed.read_text(encoding="utf-8")) == json.loads(
        json.dumps(written[0][episode])
    )


def test_usage_table_matches_the_logs_it_was_exported_from(inputs):
    root = Path(".")
    for arm, name in TRIAGE.items():
        path = Path("episodes") / name
        row = add_up(
            read_raw(root / path), arm=arm, stage="answer", items=600, source=path.as_posix()
        )
        assert inputs.usage[arm] == (row,)
    small = tuple(draft_rows(root, LEADERBOARD / "gpt-6-luna", "drafts/gpt-6-luna"))
    assert inputs.usage["drafts/gpt-6-luna"] == small
    for row in reasoning_rows(root):
        assert inputs.usage[row.arm] == (row,)


def test_every_warranty_case_is_accounted_for():
    for outcome in warranty_outcomes(Path(".")).values():
        assert outcome.resolved + outcome.handed_over + outcome.acted_wrongly == outcome.cases


def test_the_warranty_options_include_the_case_that_was_decided(written):
    case = written[0]["s6-e11-business-case"]
    agent = case["warranty_options"]["warranty/agent-rules"]
    errors = case["warranty_errors"]

    assert agent["net_present_value"] == case["systems"]["warranty"]["net_present_value"]
    assert agent["net_present_value"] == errors["value_at_rate"][1]
    assert errors["most_wrong_that_would_be_funded"] <= errors["most_wrong_with_positive_value"]


def test_a_prompt_read_from_the_cache_is_priced_from_its_recorded_counts(inputs):
    first = {"input_tokens": 1155, "cached_tokens": 0, "written_tokens": 1155, "output_tokens": 0}
    second = {**first, "cached_tokens": 1155, "written_tokens": 0}

    # gpt-6-luna: 0.125 to store, 0.01 to read back, per million tokens.
    assert _call_cost(inputs, "gpt-6-luna", first) == pytest.approx(1155 * 0.125 / 1e6)
    assert _call_cost(inputs, "gpt-6-luna", second) == pytest.approx(1155 * 0.01 / 1e6)


def test_e2_has_no_gap_result_before_its_run(inputs, tmp_path):
    assert e2_gap_costs(replace(inputs, root=tmp_path)) is None


def test_a_switch_that_saves_nothing_never_pays():
    assert _contacts_to_pay(1200, 0.1) == 1000
    assert _contacts_to_pay(1200, 0) is None


def test_a_perfect_router_is_a_ceiling(written):
    for route in written[0]["s6-e7-model-routing"]["routes"].values():
        assert route["perfect"]["right"] >= max(
            route["dear_only"]["right"], route["when_cheap_declines"]["right"]
        )


def test_the_recap_chart_sets_the_pipeline_beside_the_agent(written):
    bars = charts.recap(written[0]["s6-e11-business-case"])
    assert [label.split("\n")[0] for label in bars.categories] == [
        "Triage",
        "Reply drafts",
        "Warranty pipeline",
        "Warranty agent",
    ]
    assert bars.categories[-1].endswith("Not yet")


def test_charts_draw_from_the_results(written, tmp_path):
    episode = "s6-e11-business-case"
    paths = charts.draw_all({episode: written[0][episode]}, tmp_path)

    assert paths and all(p.exists() for p in paths)
    for name, build in charts.CHARTS.items():
        bars = build(written[0][name])
        assert all(len(values) == len(bars.categories) for _, values in bars.series)


def test_cost_command_prices_a_readers_own_task():
    args = ["economics", "cost", "--model", "gpt-6-luna", "--output-tokens", "100"]
    long = RUN.invoke(app, [*args, "--input-tokens", "2000", "--volume", "1000"])
    short = RUN.invoke(app, [*args, "--input-tokens", "100", "--volume", "1000"])

    assert long.exit_code == short.exit_code == 0
    assert "0.2500 to 0.3000" in long.output
    assert "0.0600" in short.output and " to " not in short.output


def test_cost_command_refuses_an_unknown_model():
    args = ["--input-tokens", "1", "--output-tokens", "1", "--volume", "1"]
    shown = RUN.invoke(app, ["economics", "cost", "--model", "nope", *args])

    assert shown.exit_code == 1
    assert "No price for nope" in shown.output


def test_case_command_reads_a_readers_own_sheet(tmp_path):
    shown = RUN.invoke(app, ["economics", "case"])
    full = RUN.invoke(app, ["economics", "case", "--json"])
    missing = RUN.invoke(app, ["economics", "case", "--assumptions", str(tmp_path / "x.yaml")])

    assert "Warranty case agent: Do not fund" in shown.output
    assert json.loads(full.output)["triage"]["fund"] is True
    assert missing.exit_code == 1


def test_results_command_writes_every_episode(tmp_path):
    shown = RUN.invoke(app, ["economics", "results", "--out", str(tmp_path), "--no-charts"])

    assert shown.exit_code == 0, shown.output
    assert len(list(tmp_path.glob("*/results/*.json"))) == len(EPISODES)


def test_export_command_refuses_an_empty_cache(tmp_path):
    out = tmp_path / "usage.json"
    shown = RUN.invoke(
        app, ["economics", "export", "--cache-dir", str(tmp_path), "--out", str(out)]
    )

    assert shown.exit_code == 1
    assert not out.exists()
