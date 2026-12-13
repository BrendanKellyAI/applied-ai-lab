"""S5 E14's second client: a separate process that knows nothing of the loop. No API calls.

    uv run python episodes/s5-e14-mcp/second_client.py D-001

It launches `lab agent mcp-serve` for one dev case over stdio, as any MCP client would, lists
each server's tools with their hints, and looks up the case's order. Written to
results/second-client.md for the deck.
"""

import json
import sys
from pathlib import Path

import anyio
from mcp import Client, StdioServerParameters

HERE = Path(__file__).parent
OUT = HERE / "results" / "second-client.md"
HEADER = "| Tool | Read only | Destructive |"


def _params(case_id: str, server: str) -> StdioServerParameters:
    args = ["run", "lab", "agent", "mcp-serve", "--case-id", case_id, "--server", server]
    return StdioServerParameters(command="uv", args=[*args, "--harness"])


async def session(case_id: str) -> list[str]:
    lines = [f"# A second client: `lab agent mcp-serve`, case {case_id}", ""]
    for server in ("records", "actions"):
        async with Client(_params(case_id, server)) as client:
            info = client.server_info
            lines += [f"## {info.name if info else server}", "", HEADER, "|---|---|---|"]
            for tool in (await client.list_tools()).tools:
                hints = tool.annotations
                row = (tool.name, hints.read_only_hint, hints.destructive_hint)
                lines.append("| `{}` | {} | {} |".format(*row))
            lines.append("")
            if server == "records":
                order = await client.call_tool("lookup_order", {"product": ""})
                lines += ["`lookup_order` with an empty product:", "", "```json"]
                lines += [json.dumps(json.loads(order.content[0].text), indent=1), "```", ""]
            else:
                book = await client.call_tool("lookup_order", {"product": ""})
                lines += ["`lookup_order` asked of the actions server:", "", "```json"]
                lines += [book.content[0].text, "```", ""]
    return lines


def main() -> None:
    case_id = sys.argv[1] if len(sys.argv) > 1 else "D-001"
    lines = anyio.run(session, case_id)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("\n".join(lines), encoding="utf-8")
    print(OUT)


if __name__ == "__main__":
    main()
