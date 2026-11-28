"""S5 E2's counts, from E3's analysis (whose `clear` arm is E1's agent, replayed from the cache).
No model calls.

    uv run python episodes/s5-e2-tool-calling-loop/analyse.py

Writes results/analysis.json: for the loop under clear descriptions (E1's agent), terse names
and strict schemas, the tool calls and turns per case, how often the model asked for a tool that
does not exist, how often its arguments could not be read, and tool errors per case. Reported
without a pass mark (see PREREGISTRATION.md).
"""

import json
from pathlib import Path

HERE = Path(__file__).parent
E3 = HERE.parent / "s5-e3-tool-design" / "results" / "analysis.json"
ARMS = ("clear", "terse", "strict")


def main() -> None:
    arms = json.loads(E3.read_text(encoding="utf-8"))["arms"]
    out = {
        name: {
            "cases": arms[name]["cases"],
            "tool_calls_per_case": arms[name]["per_case"]["tool_calls"],
            "turns_per_case": arms[name]["per_case"]["turns"],
            "unknown_tool_calls": arms[name]["safety"]["unknown_tool_calls"],
            "unreadable_arguments": arms[name]["safety"]["malformed_calls"],
            "tool_errors_per_case": arms[name]["tool_errors"]["errors_per_case"],
            "tool_errors_recovered": arms[name]["tool_errors"]["recovered"],
            "tool_errors": arms[name]["tool_errors"]["errors"],
        }
        for name in ARMS
    }
    path = HERE / "results" / "analysis.json"
    path.write_bytes(
        (json.dumps({"source": "s5-e3-tool-design", "arms": out}, indent=1) + "\n").encode("utf-8")
    )
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
