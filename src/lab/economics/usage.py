"""Recorded token usage as a small table: counts only, no prompts and no answers.

`season6/usage.json` is exported once from each season's committed logs. Season 5's logs do not
keep cached tokens for an agent's own turns; those come from the local response cache, so the
export refuses to run when any of them is missing rather than count it as uncached.
"""

import json
from collections.abc import Iterable, Mapping, Sequence
from pathlib import Path
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator

from lab.config import ConfigError

USAGE_FILE = Path("season6/usage.json")
# Shortest prompt OpenAI caches, and so may bill at the cache write rate.
CACHE_MINIMUM = 1024


class Usage(BaseModel):
    """Tokens for one arm at one stage, summed over its calls."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    arm: str
    stage: str
    model: str
    items: int = Field(gt=0)
    calls: int = Field(ge=0)
    # Every input token, cached ones included.
    input_tokens: int = Field(ge=0)
    cached_tokens: int = Field(ge=0)
    # Uncached tokens in prompts long enough to be cached.
    long_fresh_tokens: int = Field(ge=0)
    # Tokens the provider reported storing. None before Season 6, which did not record it.
    written_tokens: int | None = Field(default=None, ge=0)
    # Every output token, reasoning included.
    output_tokens: int = Field(ge=0)
    reasoning_tokens: int = Field(ge=0)
    source: str

    @model_validator(mode="after")
    def _parts_fit(self) -> "Usage":
        if self.cached_tokens > self.input_tokens or self.reasoning_tokens > self.output_tokens:
            raise ValueError(f"{self.arm} {self.stage}: a part is larger than its whole")
        if self.long_fresh_tokens > self.fresh_tokens:
            raise ValueError(f"{self.arm} {self.stage}: more long uncached tokens than uncached")
        return self

    @property
    def fresh_tokens(self) -> int:
        return self.input_tokens - self.cached_tokens


def add_up(
    results: Iterable[Mapping[str, Any]],
    *,
    arm: str,
    stage: str,
    items: int,
    source: str,
    model: str | None = None,
) -> Usage:
    """One usage row from recorded results, whichever season wrote them."""
    results = list(results)
    rows = [_counts(r) for r in results]
    writes = [r.get("cache_write_tokens") for r in results]
    models = {r["model_requested"] for r in results if "model_requested" in r}
    if model is None:
        if len(models) != 1:
            raise ConfigError(f"{source}: expected one model, found {sorted(models)}")
        model = models.pop()
    return Usage(
        arm=arm,
        stage=stage,
        model=model,
        items=items,
        calls=len(rows),
        input_tokens=sum(r[0] for r in rows),
        cached_tokens=sum(r[1] for r in rows),
        long_fresh_tokens=sum(r[0] - r[1] for r in rows if r[0] >= CACHE_MINIMUM),
        output_tokens=sum(r[2] for r in rows),
        reasoning_tokens=sum(r[3] for r in rows),
        written_tokens=sum(writes) if all(w is not None for w in writes) else None,
        source=source,
    )


def _counts(result: Mapping[str, Any]) -> tuple[int, int, int, int]:
    cached = int(result.get("cached_input_tokens") or 0)
    total = int(result["input_tokens"])
    # Anthropic reports input without the cached or stored parts; the others include them.
    if result.get("provider") == "anthropic":
        total += cached + int(result.get("cache_write_tokens") or 0)
    output = int(result["output_tokens"])
    return total, cached, output, int(result.get("reasoning_tokens") or 0)


def read_raw(path: Path) -> list[dict[str, Any]]:
    """The last successful result for each request in a raw log."""
    kept: dict[str, dict[str, Any]] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        row = json.loads(line)
        if row.get("result") is not None and not row["result"].get("error"):
            kept[row["call_id"]] = {**row["result"], "cell": row["cell"], "mode": row["mode"]}
    return list(kept.values())


def agent_turns(folder: Path, cache_root: Path, provider: str = "openai") -> list[dict[str, Any]]:
    """Each agent turn's counts, with its cached tokens from the local response cache."""
    turns: list[dict[str, Any]] = []
    missing = 0
    for line in (folder / "runs.jsonl").read_text(encoding="utf-8").splitlines():
        for turn in json.loads(line)["turns"]:
            digest = turn["request_hash"]
            path = cache_root / provider / digest[:2] / f"{digest}.json"
            if not path.exists():
                missing += 1
                continue
            turns.append(json.loads(path.read_text(encoding="utf-8"))["result"])
    if missing:
        raise ConfigError(
            f"{folder}: {missing} turns are not in the response cache at {cache_root}, so their "
            "cached tokens are unknown. Use the committed usage table instead."
        )
    return turns


def write_usage(path: Path, rows: Sequence[Usage]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    data = [r.model_dump() for r in sorted(rows, key=lambda r: (r.arm, r.stage))]
    path.write_text(json.dumps(data, indent=1) + "\n", encoding="utf-8", newline="\n")


def load_usage(path: Path = USAGE_FILE) -> dict[str, tuple[Usage, ...]]:
    """Usage rows by arm."""
    try:
        rows = [Usage.model_validate(r) for r in json.loads(path.read_text(encoding="utf-8"))]
    except FileNotFoundError as exc:
        raise ConfigError(f"{path} does not exist: run `lab economics export`") from exc
    except (json.JSONDecodeError, ValidationError) as exc:
        raise ConfigError(f"{path} is not a valid usage table:\n{exc}") from exc
    return {arm: tuple(r for r in rows if r.arm == arm) for arm in sorted({r.arm for r in rows})}
