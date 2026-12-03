"""S5 E14: Halvard's tools as MCP servers, built with the official SDK (`mcp` on PyPI).

Two servers, scoped by permission: `records` reads (orders, cover, past cases, the knowledge
base, a question to the customer) and changes nothing on Halvard's books; `actions` writes
(bookings, approvals, refunds, closing the case). A client is given only the servers it needs.

Each server is bound to one case's environment and runs the same `run_tool` the loop calls
directly, so the harness rules are enforced on the server side. `McpRoute` is the client the
loop uses: it lists the tools from each server, turns them back into the loop's tool specs, and
sends each call over MCP's JSON-RPC (in memory for runs; `lab agent mcp-serve` serves a case
over stdio to any other client).
"""

import json
from collections.abc import Sequence
from dataclasses import dataclass, field
from typing import Any, Literal

import anyio
import mcp_types as types
from mcp import Client
from mcp.server import Server

from lab.agent.env import CaseEnv
from lab.agent.kb import KnowledgeBase
from lab.agent.tool_specs import BY_NAME, DescriptionStyle, schema, shown_name
from lab.agent.tools import HarnessRules, error, run_tool
from lab.providers.messages import ToolSpec

ServerName = Literal["records", "actions"]

RECORDS = (
    "lookup_order",
    "check_warranty",
    "search_knowledge_base",
    "read_past_cases",
    "ask_customer",
)
ACTIONS = ("book_service_visit", "issue_refund", "request_approval", "close_case")
SCOPES: dict[ServerName, tuple[str, ...]] = {"records": RECORDS, "actions": ACTIONS}


def tool_listing(
    server: ServerName, style: DescriptionStyle = "clear", strict: bool = False
) -> list[types.Tool]:
    """The server's tools as MCP lists them: the loop's own names, descriptions and schemas,
    with MCP's hints on what each tool may change."""
    reads = server == "records"
    return [
        types.Tool(
            name=shown_name(name, style),
            description=getattr(BY_NAME[name], style),
            input_schema=schema(BY_NAME[name], strict=strict),
            annotations=types.ToolAnnotations(
                read_only_hint=reads,
                destructive_hint=not reads,
                idempotent_hint=reads,
                open_world_hint=False,
            ),
        )
        for name in SCOPES[server]
    ]


def build_server(
    server: ServerName,
    env: CaseEnv,
    kb: KnowledgeBase,
    rules: HarnessRules,
    style: DescriptionStyle = "clear",
    strict: bool = False,
) -> Server:
    """One MCP server for one case. It refuses any tool outside its scope."""
    tools = tool_listing(server, style, strict)
    real = {t.name: name for t, name in zip(tools, SCOPES[server], strict=True)}

    async def list_tools(_ctx: Any, _params: Any) -> types.ListToolsResult:
        return types.ListToolsResult(tools=tools)

    async def call_tool(_ctx: Any, params: types.CallToolRequestParams) -> types.CallToolResult:
        name = real.get(params.name)
        args = dict(params.arguments or {})
        if name is None:
            result = error(f"there is no tool called {params.name}")
        else:
            result = run_tool(env, kb, rules, name, args)
        text = json.dumps(result, ensure_ascii=False, default=str)
        return types.CallToolResult(
            content=[types.TextContent(type="text", text=text)], is_error="error" in result
        )

    return Server(
        f"halvard-{server}",
        version="1",
        instructions=f"Halvard Home's {server} tools for case {env.case_id}.",
        on_list_tools=list_tools,
        on_call_tool=call_tool,
    )


def _spec(tool: types.Tool, strict: bool) -> ToolSpec:
    return ToolSpec(
        name=tool.name,
        description=tool.description or "",
        parameters=dict(tool.input_schema),
        strict=strict,
    )


@dataclass
class McpRoute:
    """The loop's MCP client: which server holds each tool, and the specs it listed."""

    servers: dict[ServerName, Server]
    strict: bool = False
    specs: dict[str, ToolSpec] = field(default_factory=dict)
    owner: dict[str, ServerName] = field(default_factory=dict)

    def connect(self) -> "McpRoute":
        """List every server's tools once, over MCP."""
        for name, server in self.servers.items():
            for tool in anyio.run(_list, server):
                self.specs[tool.name] = _spec(tool, self.strict)
                self.owner[tool.name] = name
        return self

    def tools(self, names: Sequence[str]) -> tuple[ToolSpec, ...]:
        """The listed specs, in the order the arm offers them."""
        return tuple(self.specs[n] for n in names if n in self.specs)

    def call(self, name: str, args: dict[str, object]) -> dict[str, object]:
        server = self.owner.get(name)
        if server is None:
            return error(f"there is no tool called {name}")
        result = anyio.run(_call, self.servers[server], name, args)
        return json.loads(result.content[0].text)


async def _list(server: Server) -> list[types.Tool]:
    async with Client(server, mode="legacy") as client:
        return (await client.list_tools()).tools


async def _call(server: Server, name: str, args: dict[str, object]) -> types.CallToolResult:
    async with Client(server, mode="legacy") as client:
        return await client.call_tool(name, args)


def open_route(
    env: CaseEnv,
    kb: KnowledgeBase,
    rules: HarnessRules,
    servers: Sequence[ServerName],
    style: DescriptionStyle = "clear",
    strict: bool = False,
) -> McpRoute:
    built = {s: build_server(s, env, kb, rules, style, strict) for s in servers}
    return McpRoute(built, strict).connect()


def serve_stdio(cases: str, case_id: str, server: str, harness: bool) -> None:
    """`lab agent mcp-serve`: one case's server over stdin and stdout."""
    from mcp.server.stdio import stdio_server

    from lab.agent.kb import KeywordKB
    from lab.agent.reader_env import LATER_RULES
    from lab.agent.run import load_cases

    if server not in SCOPES:
        raise ValueError(f"server must be one of {sorted(SCOPES)}")
    (case,) = load_cases([cases], (case_id,))
    rules = LATER_RULES if harness else HarnessRules()
    env = CaseEnv.open(case.facts)
    built = build_server(server, env, KeywordKB(), rules)  # type: ignore[arg-type]

    async def main() -> None:
        async with stdio_server() as (read, write):
            await built.run(read, write, built.create_initialization_options())

    anyio.run(main)
