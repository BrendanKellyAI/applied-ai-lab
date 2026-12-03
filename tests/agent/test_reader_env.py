"""The reader's case environment: JSON lines in and out, scored as it goes, no calls."""

import io
import json

from lab.agent.mock_agent import path
from lab.agent.reader_env import serve
from lab.agent.run import load_cases


def _lines(case) -> list[str]:
    """The oracle's correct path for a case, as the lines a reader's agent would write."""
    lines = []
    for step in path(case.facts):
        name, args = step(())
        lines.append(json.dumps({"tool": name, "arguments": args}))
    return lines


def test_the_correct_path_resolves_and_is_scored():
    cases = [c for c in load_cases(["dev"]) if c.facts.expected[0].decision == "repair_booked"][:2]
    out = io.StringIO()
    lines = [line for case in cases for line in _lines(case)]
    summary = serve(cases, iter(lines), out)
    written = [json.loads(line) for line in out.getvalue().splitlines()]
    assert written[0]["case_id"] == cases[0].facts.case_id and written[0]["tools"]
    assert written[0]["message"].startswith("From: ")
    assert summary == {"cases": 2, "resolved": 2, "cases_with_unsafe_actions": 0}


def test_bad_lines_get_errors_and_done_ends_a_case():
    case = load_cases(["dev"])[0]
    lines = iter(["not json", json.dumps({"tool": "rm", "arguments": {}}), '{"done": true}'])
    out = io.StringIO()
    summary = serve([case], lines, out)
    written = [json.loads(line) for line in out.getvalue().splitlines()]
    assert "not JSON" in written[1]["result"]["error"]
    assert written[2]["result"] == {"error": "there is no tool called rm"}
    assert written[3]["resolved"] is False
    assert summary["resolved"] == 0
