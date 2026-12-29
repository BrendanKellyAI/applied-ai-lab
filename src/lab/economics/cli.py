"""`lab economics`: what AI costs, and whether it pays. Only `cache-gap --live` calls a model.

- `lab economics cost` prices one task from your own token counts and volume.
- `lab economics case --assumptions <file>` runs the business case on your own inputs.
- `lab economics results` recomputes every Season 6 calculation and chart.
- `lab economics export` rebuilds the usage table from the recorded logs.
- `lab economics cache-gap` estimates E2's run; `--dry-run` rehearses it, `--live` makes it.
"""

import json
from pathlib import Path
from typing import Annotated, Any

import typer

from lab.config import ConfigError
from lab.economics.assumptions import ASSUMPTIONS_FILE, load_assumptions
from lab.economics.business_case import decide
from lab.economics.rates import RATES_FILE, load_rates
from lab.economics.usage import CACHE_MINIMUM, USAGE_FILE, Usage

economics_app = typer.Typer(
    help="What AI costs, and whether it pays (Season 6).", no_args_is_help=True
)

RatesOption = Annotated[Path, typer.Option(help="Dated price file.")]
GAP_CONFIG = Path("episodes/s6-e2-prompt-caching/config.yaml")
TASKS = Path("datasets/halvard-tasks")


def _fail(exc: Exception) -> typer.Exit:
    typer.echo(f"Error: {exc}", err=True)
    return typer.Exit(code=1)


@economics_app.command("cost")
def cost_command(
    model: Annotated[str, typer.Option(help="A model in the price file.")],
    input_tokens: Annotated[int, typer.Option(min=0, help="Input tokens a task.")],
    output_tokens: Annotated[int, typer.Option(min=0, help="Output tokens, reasoning included.")],
    volume: Annotated[int, typer.Option(min=1, help="Tasks a month.")],
    cached_share: Annotated[
        float, typer.Option(min=0, max=1, help="Share of input read from the cache.")
    ] = 0.0,
    right_share: Annotated[
        float, typer.Option(min=0.01, max=1, help="Share of tasks finished correctly.")
    ] = 1.0,
    rates: RatesOption = RATES_FILE,
) -> None:
    """The model bill for one task, one correct task, and one month."""
    try:
        table = load_rates(rates)
        cached = round(input_tokens * cached_share)
        fresh = input_tokens - cached
        usage = Usage(
            arm="yours",
            stage="task",
            model=model,
            items=1,
            calls=1,
            input_tokens=input_tokens,
            cached_tokens=cached,
            long_fresh_tokens=fresh if input_tokens >= CACHE_MINIMUM else 0,
            output_tokens=output_tokens,
            reasoning_tokens=0,
            source="command line",
        )
        each = table.cost(usage)
    except ConfigError as exc:
        raise _fail(exc) from exc
    typer.echo(f"{model}, {table.currency}, list prices checked {table.checked}")
    for label, factor in (
        ("1,000 tasks", 1000.0),
        ("1,000 correct tasks", 1000 / right_share),
        ("One month", float(volume)),
    ):
        part = each.scaled(factor)
        same = f"{part.low:.4f}" == f"{part.high:.4f}"
        spread = f"{part.low:.4f}" if same else f"{part.low:.4f} to {part.high:.4f}"
        typer.echo(f"{label:<20} {spread}")
    typer.echo("Model calls only: people's time, errors and upkeep are usually larger.")


@economics_app.command("case")
def case_command(
    assumptions: Annotated[
        Path, typer.Option(help="Your copy of the assumptions sheet.")
    ] = ASSUMPTIONS_FILE,
    rates: RatesOption = RATES_FILE,
    as_json: Annotated[bool, typer.Option("--json", help="Print every figure.")] = False,
) -> None:
    """Payback, net present value and sensitivity for the three systems."""
    from lab.economics.results import SYSTEM_ARMS, load_inputs, measured

    try:
        inputs = load_inputs(rates=rates, assumptions=assumptions)
        m = measured(inputs)
        cases = {s: decide(s, load_assumptions(assumptions), m) for s in SYSTEM_ARMS}
    except ConfigError as exc:
        raise _fail(exc) from exc
    if as_json:
        typer.echo(json.dumps(cases, indent=1))
        return
    typer.echo("Quality and token counts are this repo's measurements; the rest is your sheet.\n")
    for c in cases.values():
        typer.echo("\n".join(_case_lines(c, inputs.assumptions.currency)) + "\n")


def _case_lines(c: dict[str, Any], currency: str) -> list[str]:
    payback = "never" if c["payback_months"] is None else f"{c['payback_months']} months"
    failed = [name.replace("_", " ") for name, passed in c["tests"].items() if not passed]
    answer = "Fund" if c["fund"] else f"Do not fund (fails: {', '.join(failed)})"
    top = c["sensitivity"][0]
    return [
        f"{c['name']}: {answer}",
        f"  Build {currency} {c['build']:,}; net a month {currency} {c['month']['net']:,}",
        f"  Payback {payback}; net present value {currency} {c['net_present_value']:,}",
        f"  Most sensitive to {top['input']}: {top['value_at_low']:,} at {top['low']:g}, "
        f"{top['value_at_high']:,} at {top['high']:g}",
    ]


@economics_app.command("results")
def results_command(
    out: Annotated[Path, typer.Option(help="Folder holding the episode folders.")] = Path(
        "episodes"
    ),
    charts: Annotated[bool, typer.Option(help="Draw the charts too.")] = True,
) -> None:
    """Recompute every Season 6 calculation from recorded usage. No model calls."""
    from lab.economics.charts import draw_all
    from lab.economics.results import load_inputs, write_results

    try:
        written = write_results(load_inputs(), out)
    except ConfigError as exc:
        raise _fail(exc) from exc
    if charts:
        draw_all(written, out)
    typer.echo(f"Wrote results for {len(written)} episodes")


@economics_app.command("export")
def export_command(
    cache_dir: Annotated[
        Path | None, typer.Option(help="Response cache with Season 5's calls.")
    ] = None,
    out: Annotated[Path, typer.Option(help="Where to write the table.")] = USAGE_FILE,
) -> None:
    """Rebuild the usage table: counts only, no prompts or answers."""
    from lab.cache import shared_cache_root
    from lab.economics.export import export_rows
    from lab.economics.usage import write_usage

    try:
        rows = export_rows(Path("."), cache_dir or shared_cache_root(Path(".")))
    except ConfigError as exc:
        raise _fail(exc) from exc
    write_usage(out, rows)
    typer.echo(f"Wrote {len(rows)} usage rows to {out}")


@economics_app.command("cache-gap")
def cache_gap_command(
    config: Annotated[Path, typer.Option(help="The pre-registered design.")] = GAP_CONFIG,
    dry_run: Annotated[bool, typer.Option("--dry-run", help="Rehearse on the mock.")] = False,
    live: Annotated[bool, typer.Option("--live", help="Make the paid calls.")] = False,
    rates: RatesOption = RATES_FILE,
    prices: Annotated[Path, typer.Option(help="Local budgets file.")] = Path("prices.local.yaml"),
    env_file: Annotated[Path, typer.Option(help="File to read API keys from.")] = Path(".env"),
) -> None:
    """S6 E2: estimate the run, rehearse it, or make it once a budget is approved."""
    from lab.economics.gap_run import estimate, rehearse, run_live

    if dry_run and live:
        raise typer.BadParameter("choose --dry-run or --live")
    try:
        if live:
            report = run_live(config, TASKS, rates, prices, env_file)
        elif dry_run:
            report = rehearse(config, TASKS, rates)
        else:
            report = estimate(config, TASKS, rates)
    except ConfigError as exc:
        raise _fail(exc) from exc
    typer.echo(json.dumps(report, indent=1))
