import pytest
import yaml

from lab.config import ConfigError
from lab.economics.assumptions import ASSUMPTIONS_FILE, load_assumptions
from lab.economics.business_case import (
    Measured,
    build_cost,
    decide,
    month,
    net_present_value,
    ownership,
    payback_months,
    sensitivity,
)
from lab.economics.forecast import Forecast, budget_range, load_forecasts, spread
from lab.economics.hosting import Host, break_even_messages
from lab.economics.routing import Answer, only, perfect, replay, when_cheap_declines
from lab.economics.unit_cost import (
    Outcomes,
    agent_unit_cost,
    break_even_cost_of_wrong,
    by_hand_unit_cost,
    people_minutes,
)

VALUES = {
    "shared.gbp_per_usd": 0.5,
    "shared.staff_cost_per_minute": 1.0,
    "minutes.approval": 2.0,
    "minutes.escalation": 10.0,
    "warranty.cost_of_wrong": 50.0,
    "warranty.wrong_by_hand": 0.1,
    "warranty.minutes_by_hand": 20.0,
}
CAREFUL = Outcomes(100, 60, handed_over=30, handed_over_rightly=10, acted_wrongly=0, approvals=5)
BOLD = Outcomes(100, 80, handed_over=0, handed_over_rightly=10, acted_wrongly=10, approvals=5)


@pytest.fixture(scope="module")
def sheet():
    return load_assumptions()


@pytest.fixture
def facts():
    return Measured({"triage": 0.0, "drafts": 0.0, "warranty": 0.0}, 0.02, 0.9, BOLD)


def test_people_are_paid_for_approvals_and_every_case_they_take_over():
    assert people_minutes(CAREFUL, VALUES) == pytest.approx(4.1)


def test_unit_cost_adds_model_people_and_errors():
    cost = agent_unit_cost(BOLD, 0.2, VALUES)

    assert (cost.model, cost.people, cost.errors) == pytest.approx((0.1, 1.1, 5.0))
    assert cost.per_resolved == pytest.approx(6.2 / 0.8)
    assert cost.as_dict()["total"] == pytest.approx(6.2)


def test_work_by_hand_costs_time_and_its_own_errors():
    assert by_hand_unit_cost(VALUES).total == pytest.approx(25.0)


def test_break_even_cost_of_an_error():
    even = break_even_cost_of_wrong(CAREFUL, 0, BOLD, 0, VALUES)

    assert even == pytest.approx(30.0)
    at_even = {**VALUES, "warranty.cost_of_wrong": even}
    assert agent_unit_cost(CAREFUL, 0, at_even).total == pytest.approx(
        agent_unit_cost(BOLD, 0, at_even).total
    )
    assert break_even_cost_of_wrong(BOLD, 0, BOLD, 0, VALUES) is None
    # Cheaper to run and fewer errors: no cost of an error makes the other one better.
    free = Outcomes(100, 100, 0, 0, 0, 0)
    assert break_even_cost_of_wrong(free, 0, BOLD, 0, VALUES) is None


def test_payback_and_present_value():
    assert payback_months(1200, 100) == 12
    assert payback_months(1200, 0) is None
    assert net_present_value(1200, 100, 0.0, 3) == pytest.approx(2400)
    assert net_present_value(1200, 100, 0.1, 3) < 2400
    # A year's delay is discounted by exactly the annual rate.
    twelfth = net_present_value(0, 1, 0.1, 2) - net_present_value(0, 1, 0.1, 1)
    assert twelfth == pytest.approx(net_present_value(0, 1, 0.1, 1) / 1.1)


def test_halvards_sheet_is_complete_and_in_order(sheet):
    assert set(sheet.names) == {"triage", "drafts", "warranty"}
    assert all(r.low <= r.value <= r.high for r in sheet.inputs.values())


def test_unknown_overrides_are_refused(sheet):
    with pytest.raises(ConfigError, match="Unknown input"):
        sheet.values({"triage.volumes": 1})


@pytest.mark.parametrize(
    ("damage", "message"),
    [
        (lambda d: d["shared"].pop("years"), "missing"),
        (lambda d: d["shared"]["day_rate"].update(low=9999), "in order"),
        (lambda d: d.update(systems=[]), "not a valid"),
        (lambda d: d["systems"]["triage"].pop("volume"), "missing inputs: triage.volume"),
        (lambda d: d["shared"].update(typo=dict(value=1, low=1, high=1)), "unknown inputs"),
        (lambda d: d["systems"]["drafts"]["adoption"].update(value=90, high=90), "is a share"),
        (lambda d: d["systems"]["drafts"]["volume"].update(low=0), "above zero"),
    ],
)
def test_damaged_sheets_are_refused(tmp_path, damage, message):
    raw = yaml.safe_load(ASSUMPTIONS_FILE.read_text(encoding="utf-8"))
    damage(raw)
    path = tmp_path / "a.yaml"
    path.write_text(yaml.safe_dump(raw), encoding="utf-8")
    with pytest.raises(ConfigError, match=message):
        load_assumptions(path)


def test_a_missing_sheet_is_refused(tmp_path):
    with pytest.raises(ConfigError, match="does not exist"):
        load_assumptions(tmp_path / "none.yaml")


def test_only_realised_time_counts_as_a_saving(sheet, facts):
    half = month("triage", sheet.values(), facts).people_saved
    full = month("triage", sheet.values({"shared.share_of_time_realised": 0.9}), facts)

    assert full.people_saved == pytest.approx(half * 0.9 / 0.5)


def test_a_system_that_errs_more_than_people_has_a_negative_error_line(sheet, facts):
    assert month("warranty", sheet.values(), facts).errors_saved < 0


@pytest.mark.parametrize("system", ["triage", "drafts", "warranty"])
def test_ownership_lines_add_up_and_a_decision_has_every_part(sheet, facts, system):
    lines = ownership(system, sheet, facts)
    case = decide(system, sheet, facts)

    assert sum(v for k, v in lines.items() if k != "total") == pytest.approx(lines["total"])
    assert lines["build"] == build_cost(system, sheet.values())
    assert case["fund"] == all(case["tests"].values())
    swings = [row["swing"] for row in case["sensitivity"]]
    assert swings == sorted(swings, reverse=True)


def test_sensitivity_checks_only_inputs_that_matter(sheet, facts):
    triage = {row["input"].split(".")[0] for row in sensitivity("triage", sheet, facts)}
    warranty = {row["input"].split(".")[0] for row in sensitivity("warranty", sheet, facts)}

    assert triage == {"shared", "triage"}
    assert warranty == {"shared", "minutes", "warranty"}


def test_a_system_that_never_pays_is_not_funded(sheet, facts):
    useless = Measured(facts.model_usd, 1.0, 0.0, facts.warranty)
    case = decide("triage", sheet, useless)

    assert case["payback_months"] is None
    assert not case["fund"]


def test_hosting_break_even_and_capacity():
    host = Host(usd_per_hour=1.0, seconds_per_1000=360)

    assert host.capacity == pytest.approx(7_300_000)
    assert host.by_the_hour(10_000) == pytest.approx(1.0)
    assert break_even_messages(host, 0.001) == pytest.approx(730_000)
    # Below this API price one machine could never answer enough to catch up.
    assert break_even_messages(host, 0.00001) is None
    with pytest.raises(ValueError):
        break_even_messages(host, 0)


def test_router_replay():
    cheap = {
        "a": Answer(True, False, 1), "b": Answer(False, True, 1),
        "c": Answer(False, False, 1), "d": Answer(True, True, 1),
    }  # fmt: skip
    dear = {k: Answer(k != "d", False, 10) for k in cheap}

    assert only(dear).right == 3
    declines = replay(cheap, dear, when_cheap_declines, call_cheap_first=True)
    assert (declines.right, declines.usd, declines.escalated) == (2, 24, 2)
    best = replay(cheap, dear, perfect, call_cheap_first=False)
    assert (best.right, best.usd, best.escalated) == (4, 22, 2)
    with pytest.raises(ValueError, match="same questions"):
        replay(cheap, {"a": dear["a"]}, perfect, call_cheap_first=False)


def test_forecast_spread_and_budget_range():
    def run(estimated, actual):
        return Forecast(run="r", basis="dry_run", estimated=estimated, actual=actual, source="s")

    found = spread([run(1, 0.5), run(1, 1), run(2, 3)], "dry_run")
    assert (found.runs, found.lowest, found.median, found.highest) == (3, 0.5, 1, 1.5)
    assert budget_range(100, found) == (50, 150)
    with pytest.raises(ValueError, match="own_pilot"):
        spread([run(1, 1)], "own_pilot")


def test_committed_forecasts_load_and_broken_ones_do_not(tmp_path):
    assert len(load_forecasts()) == 21
    (tmp_path / "f.yaml").write_text("runs: 3", encoding="utf-8")
    with pytest.raises(ConfigError):
        load_forecasts(tmp_path / "f.yaml")
