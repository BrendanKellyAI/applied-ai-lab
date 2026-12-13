"""E11: a paused case on disk. Everything the loop needs to carry on, and nothing else.

A checkpoint is a folder with two files: `case.json` (the conversation so far, the turns and
tool events, the tool calls still to run in the paused turn, and the case's own state) and
`world.sqlite` (the case's database, serialised). Services a new process builds again for
itself (the model caller, the knowledge base, the instructions and tools from the config) are
not saved. Reading a checkpoint gives plain data; the loop turns it back into its own objects.
"""

import json
import sqlite3
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from lab.agent.env import CaseState

VERSION = 1
CASE_FILE = "case.json"
WORLD_FILE = "world.sqlite"


@dataclass(frozen=True)
class Snapshot:
    """A paused case as plain data: lists of dicts for the loop to validate into its models."""

    case_id: str
    arm: str
    index: int
    pending: list[dict[str, Any]]
    history: list[dict[str, Any]]
    turns: list[dict[str, Any]]
    events: list[dict[str, Any]]
    checked: list[list[str]]
    input_total: int
    pauses: list[dict[str, Any]]
    state: dict[str, Any]


def write(folder: Path, snapshot: Snapshot, db: sqlite3.Connection) -> Path:
    """Write the snapshot and the database to `folder`; returns the folder."""
    folder.mkdir(parents=True, exist_ok=True)
    data = {"version": VERSION, **asdict(snapshot)}
    (folder / CASE_FILE).write_text(json.dumps(data), encoding="utf-8", newline="\n")
    (folder / WORLD_FILE).write_bytes(db.serialize())
    return folder


def read(folder: Path) -> tuple[Snapshot, sqlite3.Connection]:
    """The snapshot and a fresh in-memory database holding the saved one."""
    data = json.loads((folder / CASE_FILE).read_text(encoding="utf-8"))
    if data.pop("version") != VERSION:
        raise ValueError(f"checkpoint {folder} was written by another version")
    db = sqlite3.connect(":memory:", check_same_thread=False)
    db.deserialize((folder / WORLD_FILE).read_bytes())
    db.row_factory = sqlite3.Row
    return Snapshot(**data), db


def state_from(data: dict[str, Any]) -> CaseState:
    """A CaseState from its JSON form (JSON keeps tuples as lists)."""
    return CaseState(**{**data, "questions": [tuple(q) for q in data["questions"]]})
