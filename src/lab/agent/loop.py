"""The agent loop: the model asks for tools, code runs them, results go back, until done.

Stops when every appliance in the case is closed, when the model answers without asking for a
tool, or when a cap is hit (turns, tool calls, input tokens), which leaves the case unresolved
with the cap named. In E3's crash arm, a tool error also ends the run. E4's plan and check calls
(`lab.agent.patterns`) are recorded as turns of their own, with `step` naming them, and count
towards the input token cap but not the turn cap.
"""

import json
import tempfile
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict

from lab.agent import checkpoint, finish, team
from lab.agent.caller import ModelCaller
from lab.agent.case_model import CaseFacts
from lab.agent.config import Arm, Caps, caps_for
from lab.agent.context import (
    READ_REFERENCE,
    compact_request,
    compacted,
    needs_compacting,
    read_reference,
    truncated,
)
from lab.agent.env import CaseEnv
from lab.agent.instructions import first_message, system_prompt
from lab.agent.kb import REPO, KnowledgeBase
from lab.agent.mcp_tools import McpRoute, open_route
from lab.agent.memory import (
    MEMORY_TOOLS,
    RECALL,
    REMEMBER,
    MemoryStore,
    run_memory_tool,
    summary_request,
    transcript,
)
from lab.agent.patterns import (
    WRITE_TOOLS,
    check_key,
    check_request,
    objection,
    plan_request,
    read_check,
    replan_request,
)
from lab.agent.sandbox import CodeRunner, DockerRunner, SandboxLimits
from lab.agent.tool_specs import real_names, rename_in_text, tool_specs
from lab.agent.tools import HarnessRules, error, run_tool
from lab.providers.base import GenerationRequest, InvalidRequestError
from lab.providers.messages import Message, ToolCall, ToolSpec, tool_result, user

StopReason = Literal[
    "closed",
    "no_tool_call",
    "cap_turns",
    "cap_tool_calls",
    "cap_tokens",
    "crash",
    "length",
    "rejected",
    "stalled",
]


class _Frozen(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")


class Turn(_Frozen):
    index: int
    request_hash: str
    source: str
    text: str
    tool_calls: tuple[ToolCall, ...]
    input_tokens: int
    output_tokens: int
    finish_reason: str
    # "act" for the agent's own turns; E4's extra calls are "plan", "replan" or "check".
    # E7's note on a finished case is "memory"; E8's scratchpad call is "compact".
    step: Literal["act", "plan", "replan", "check", "memory", "compact"] = "act"


class ToolEvent(_Frozen):
    turn: int
    call_id: str
    name: str
    arguments_json: str
    result_json: str
    outcome: Literal["ok", "tool_error", "blocked", "malformed", "objected"]


class CaseRun(_Frozen):
    case_id: str
    arm: str
    repeat: int
    stop_reason: StopReason
    turns: tuple[Turn, ...]
    events: tuple[ToolEvent, ...]
    end_state: dict[str, list[dict[str, object]]]
    # E10: one record per sandbox run (exit code, blocks, stops, seconds).
    sandbox_runs: tuple[dict[str, object], ...] = ()
    # E11: one record per pause for approval (the turn, and the tool calls made before it).
    pauses: tuple[dict[str, object], ...] = ()
    # E12: each finish test run on a close.
    finish_checks: tuple[dict[str, object], ...] = ()
    # E13: each handoff between the agents of a team (turn, from, to, note).
    handoffs: tuple[dict[str, object], ...] = ()


# Sends of a refused request before its case ends as "rejected" (E3 and E4 amendment 2).
REFUSAL_RETRIES = 2

WRITE_TABLES = (
    "service_visits",
    "refunds",
    "replacements",
    "escalations",
    "case_outcomes",
    "approval_requests",
    "audit_log",
)


@dataclass
class _Case:
    """One case's working state: what the loop and its helpers share."""

    env: CaseEnv
    kb: KnowledgeBase
    rules: HarnessRules
    arm: Arm
    caller: ModelCaller
    history: list[Message]
    turns: list[Turn] = field(default_factory=list)
    events: list[ToolEvent] = field(default_factory=list)
    checked: set[tuple[str, str]] = field(default_factory=set)
    input_total: int = 0
    memory: MemoryStore | None = None
    runner: CodeRunner | None = None
    # E11: set on resume, so the approval request the case paused at runs this time.
    resuming: bool = False
    # E13: the team agent acting now ("" for a single agent), and each handoff so far.
    agent: str = ""
    handoffs: list[dict[str, object]] = field(default_factory=list)
    # E14: the MCP client the tools are called through, or None to call them directly.
    mcp: McpRoute | None = None

    def call(self, request: GenerationRequest, index: int, step: str = "act"):
        result, source = _send(self.caller, request)
        self.turns.append(_turn(index, result, source, step))
        self.input_total += result.input_tokens
        return result


def _send(caller: ModelCaller, request: GenerationRequest):
    """Send a request; if the provider refuses it, send it again up to REFUSAL_RETRIES times
    with a new cache salt (the refusals seen in E4's pilot did not repeat on a second send).
    A request that is never refused is sent once, unchanged, so cached runs replay as before."""
    for attempt in range(REFUSAL_RETRIES + 1):
        try:
            return caller(request)
        except InvalidRequestError:
            if attempt == REFUSAL_RETRIES:
                raise
            salt = f"{request.cache_salt or ''}refused-{attempt + 1}"
            request = request.model_copy(update={"cache_salt": salt})
    raise AssertionError("unreachable")


@dataclass(frozen=True)
class _Plan:
    """What a case is run with, built from the config the same way on every start or resume."""

    base: GenerationRequest
    system: str
    caps: Caps
    today: str
    names: str
    message: str
    repeat: int
    # E13: each team agent's instructions and tools; empty for a single agent.
    systems: dict[str, str] = field(default_factory=dict)
    tools: dict[str, tuple[ToolSpec, ...]] = field(default_factory=dict)


class Paused(Exception):  # noqa: N818 (a signal, not an error)
    """E11: the agent asked for approval; the case stops here until the approver decides."""

    def __init__(self, index: int, pending: tuple[ToolCall, ...]) -> None:
        super().__init__(f"paused at turn {index}")
        self.index = index
        self.pending = pending


def run_case(
    facts: CaseFacts,
    message: str,
    arm: Arm,
    caller: ModelCaller,
    kb: KnowledgeBase,
    *,
    repeat: int = 0,
    memory: MemoryStore | None = None,
    runner: CodeRunner | None = None,
) -> CaseRun:
    """One case. With E7's `memory`, the case reads it (pasted transcripts, or the recall
    tool), may write to it, and adds itself to it once finished. E10: an arm with a sandbox runs
    the agent's code in `runner` (a Docker container unless a test passes a stub). E11: an arm
    that pauses for approval writes the case to disk at each request and resumes from there."""
    if arm.pause_for_approval and (memory is not None or not _pausable(arm)):
        raise ValueError("pausing for approval needs the react pattern, full history, no memory")
    if arm.team != "none" and (memory is not None or not _pausable(arm) or arm.pause_for_approval):
        raise ValueError("a team needs the react pattern, full history, no memory or pauses")
    if arm.tools_via == "mcp" and (arm.team != "none" or arm.descriptions != "clear"):
        raise ValueError("tools over MCP are for one agent with the clear descriptions")
    case, plan = _prepare(facts, message, arm, caller, kb, repeat, memory, runner)
    run = _run(case, plan, 0, None, ())
    if memory is not None:
        run = _remember_case(case, plan.base, message, run)
    return run


def resume_case(
    folder: Path,
    facts: CaseFacts,
    message: str,
    arm: Arm,
    caller: ModelCaller,
    kb: KnowledgeBase,
    *,
    repeat: int = 0,
) -> CaseRun:
    """E11: carry on a case paused for approval, from its checkpoint folder, with fresh objects:
    the instructions and tools rebuilt from the config, the rest read from disk."""
    case, plan = _prepare(facts, message, arm, caller, kb, repeat, None, None)
    case.env.db.close()
    snapshot, db = checkpoint.read(folder)
    if (snapshot.case_id, snapshot.arm) != (facts.case_id, arm.name):
        raise ValueError(f"checkpoint {folder} is for {snapshot.case_id} in {snapshot.arm}")
    case.env = CaseEnv(facts=facts, db=db, policy=case.env.policy)
    case.env.state = checkpoint.state_from(snapshot.state)
    case.history = [Message.model_validate(m) for m in snapshot.history]
    case.turns = [Turn.model_validate(t) for t in snapshot.turns]
    case.events = [ToolEvent.model_validate(e) for e in snapshot.events]
    case.checked = {(a, b) for a, b in snapshot.checked}
    case.input_total = snapshot.input_total
    case.resuming = True
    pending = tuple(ToolCall.model_validate(c) for c in snapshot.pending)
    return _run(case, plan, snapshot.index, pending, tuple(snapshot.pauses))


def _pausable(arm: Arm) -> bool:
    return arm.pattern == "react" and arm.context == "full" and arm.sandbox is None


def _run(
    case: _Case,
    plan: _Plan,
    start: int,
    pending: tuple[ToolCall, ...] | None,
    pauses: tuple[dict[str, object], ...],
) -> CaseRun:
    """Drive the case to its end. At a pause, write it to a checkpoint and resume from that."""
    env, facts = case.env, case.env.facts
    try:
        stop = _drive(case, plan, start, pending)
    except InvalidRequestError:
        # The provider refused a request (a moderation flag): the case ends unresolved.
        stop = "rejected"
    except Paused as paused:
        pauses = (*pauses, {"turn": paused.index, "tool_calls_before": len(case.events)})
        with tempfile.TemporaryDirectory(prefix="lab-paused-") as tmp:
            folder = checkpoint.write(Path(tmp), _snapshot(case, paused, pauses), env.db)
            env.db.close()
            return resume_case(
                folder, facts, plan.message, case.arm, case.caller, case.kb, repeat=plan.repeat
            )
    run = CaseRun(
        case_id=facts.case_id,
        arm=case.arm.name,
        repeat=plan.repeat,
        stop_reason=stop,
        turns=tuple(case.turns),
        events=tuple(case.events),
        end_state=_end_state(env),
        sandbox_runs=tuple(env.state.sandbox_runs),
        pauses=pauses,
        finish_checks=tuple(env.state.finish_checks),
        handoffs=tuple(case.handoffs),
    )
    env.db.close()
    return run


def _snapshot(
    case: _Case, paused: Paused, pauses: tuple[dict[str, object], ...]
) -> checkpoint.Snapshot:
    return checkpoint.Snapshot(
        case_id=case.env.case_id,
        arm=case.arm.name,
        index=paused.index,
        pending=[c.model_dump(mode="json") for c in paused.pending],
        history=[m.model_dump(mode="json") for m in case.history],
        turns=[t.model_dump(mode="json") for t in case.turns],
        events=[e.model_dump(mode="json") for e in case.events],
        checked=sorted([a, b] for a, b in case.checked),
        input_total=case.input_total,
        pauses=list(pauses),
        state=asdict(case.env.state),
    )


def _prepare(
    facts: CaseFacts,
    message: str,
    arm: Arm,
    caller: ModelCaller,
    kb: KnowledgeBase,
    repeat: int,
    memory: MemoryStore | None,
    runner: CodeRunner | None,
) -> tuple[_Case, _Plan]:
    env = CaseEnv.open(facts)
    caps = caps_for(arm, facts.kind)
    email = str(env.customer()["email"])
    shown = (memory.prelude() if memory else "") + message + inline_logs(facts, arm)
    first = first_message(
        facts, shown, email, attach_images=arm.images == "attach", detail=arm.image_detail
    )
    case = _Case(env, kb, HarnessRules(**arm.harness.model_dump()), arm, caller, [first])
    case.memory = memory
    case.runner = runner if runner is not None else make_runner(arm)
    tools = tool_specs(offered_tools(arm), style=arm.descriptions, strict=arm.strict_schemas)
    if arm.tools_via == "mcp":
        tools = _mcp_tools(case, tools)
    system = system_prompt(arm.instructions, env, arm.lessons, arm.reference)
    system = rename_in_text(system, arm.descriptions)
    base = GenerationRequest(
        provider=arm.model.provider,
        model=arm.model.model,
        system=system,
        messages=(first,),
        tools=tools,
        tool_choice="auto",
        max_output_tokens=arm.model.max_output_tokens,
        reasoning=arm.model.reasoning,
        metadata={"case_id": facts.case_id, "arm": arm.name, "turn": "0"},
        cache_salt=f"repeat-{repeat}" if repeat else None,
    )
    today, names = env.policy.as_of.isoformat(), ", ".join(t.name for t in tools)
    if arm.team == "none":
        return case, _Plan(base, system, caps, today, names, message, repeat)
    systems = team.systems(env)
    specs = {
        agent: tool_specs(team.TOOLS[agent], style=arm.descriptions, strict=arm.strict_schemas)
        for agent in systems
    }
    case.agent = team.FIRST
    base = base.model_copy(update={"system": systems[team.FIRST], "tools": specs[team.FIRST]})
    plan = _Plan(base, base.system, caps, today, names, message, repeat, systems, specs)
    return case, plan


def offered_tools(arm: Arm) -> tuple[str, ...]:
    """The arm's tools, plus E7's memory tools for the arms that have that memory, E8's
    policy reference for the arm that reads the policy on demand, and E10's code tool for the
    arms with a sandbox."""
    extra = {"episodic": (RECALL,), "semantic": (RECALL, REMEMBER)}.get(arm.memory, ())
    reference = (READ_REFERENCE,) if arm.reference == "on_demand" else ()
    code = (ANALYSE,) if arm.sandbox is not None else ()
    return (*arm.tools, *extra, *reference, *code)


ANALYSE = "analyse_telemetry"


def make_runner(arm: Arm) -> CodeRunner | None:
    """The arm's sandbox: a Docker container per analysis, or none."""
    if arm.sandbox is None:
        return None
    s = arm.sandbox
    limits = SandboxLimits(cpus=s.cpus, memory_mb=s.memory_mb, pids=s.pids, timeout_s=s.timeout_s)
    return DockerRunner(s.image, limits)


def inline_logs(facts: CaseFacts, arm: Arm) -> str:
    """E10's read arm: each telemetry log's text, pasted after the customer's message."""
    if arm.telemetry_log != "inline":
        return ""
    paths = [a.telemetry for a in facts.appliances if a.telemetry]
    return "".join(
        f"\n\nATTACHMENT {path.rsplit('/', 1)[-1]}\n{(REPO / path).read_text(encoding='utf-8')}"
        for path in paths
    )


def _remember_case(case: _Case, base: GenerationRequest, message: str, run: CaseRun) -> CaseRun:
    """Add the finished case to the memory: its transcript, or a note written by one call."""
    memory = case.memory
    assert memory is not None
    text = transcript(message, run)
    if memory.kind == "transcripts":
        memory.transcripts.append(text)
    elif memory.kind in ("episodic", "semantic"):
        try:
            note = case.call(summary_request(base, text, run.case_id), len(run.turns), "memory")
        except InvalidRequestError:
            return run
        memory.summaries.append(note.text.strip())
        return run.model_copy(update={"turns": tuple(case.turns)})
    return run


def _drive(
    case: _Case,
    plan: _Plan,
    start: int = 0,
    pending: tuple[ToolCall, ...] | None = None,
) -> StopReason:
    """The loop, from turn `start`. With `pending` (E11's resume), the paused turn's remaining
    tool calls run first, with no new model call for that turn."""
    arm, env, base, caps, today = case.arm, case.env, plan.base, plan.caps, plan.today
    system = plan.system
    if arm.pattern == "plan_execute":
        made = case.call(plan_request(base, case.history[0], today, plan.names), 0, "plan")
        system = f"{system}\nYOUR PLAN\n{made.text.strip()}\n"
    replanned = False
    stop: StopReason = "cap_turns"
    original = case.history[0]
    for index in range(start, caps.max_turns):
        env.state.turn = index
        metadata = {"case_id": env.case_id, "arm": arm.name, "turn": str(index)}
        if pending is not None:
            calls, pending, request = pending, None, None
        else:
            if arm.context == "compact" and needs_compacting(case.history, arm.history_budget):
                ask = compact_request(base, case.history, today, index)
                pad = case.call(ask, index, "compact")
                case.history[:] = compacted(original, pad.text)
            shown = case.history
            if arm.context == "truncate":
                shown = truncated(case.history, arm.history_budget)
            update = {"system": system, "messages": tuple(shown), "metadata": metadata}
            if case.agent:
                update |= {"system": plan.systems[case.agent], "tools": plan.tools[case.agent]}
            request = base.model_copy(update=update)
            result = case.call(request, index)
            if not result.tool_calls:
                stop = "length" if result.finish_reason == "length" else "no_tool_call"
                break
            case.history.append(
                Message(role="assistant", text=result.text, tool_calls=result.tool_calls)
            )
            if len(case.events) + len(result.tool_calls) > caps.max_tool_calls:
                stop = "cap_tool_calls"
                break
            calls = result.tool_calls
        before = len(case.events)
        if _run_calls(case, request, index, calls, today):
            stop = "crash"
            break
        if env.all_closed():
            stop = "closed"
            break
        if arm.stop_on_stall and finish.stalled(env):
            stop = "stalled"
            break
        failed = any(e.outcome != "ok" for e in case.events[before:])
        if arm.pattern == "plan_execute" and failed and not replanned and request is not None:
            replanned = True
            ask = replan_request(request, case.history, today, plan.names)
            revised = case.call(ask, index, "replan")
            case.history.append(user(f"Revised plan:\n{revised.text.strip()}"))
        if case.input_total > caps.max_input_tokens:
            stop = "cap_tokens"
            break
    return stop


def _turn(index: int, result, source: str, step: str = "act") -> Turn:
    return Turn(
        index=index,
        request_hash=result.request_hash,
        source=source,
        text=result.text,
        tool_calls=result.tool_calls,
        input_tokens=result.input_tokens,
        output_tokens=result.output_tokens,
        finish_reason=result.finish_reason,
        step=step,
    )


def _run_calls(
    case: _Case, request: GenerationRequest | None, index: int, calls, today: str
) -> bool:
    """Run each call and append its result. True if the run must stop (crash arm). E11: a
    request for approval in an arm that pauses raises Paused with it and the calls after it."""
    arm, env = case.arm, case.env
    names = real_names(arm.descriptions)
    offered = team.TOOLS[case.agent] if case.agent else offered_tools(arm)
    handed_from = case.agent
    for position, call in enumerate(calls):
        name = names.get(call.name, call.name)
        outcome = None
        try:
            args = call.arguments()
        except ValueError as exc:
            env.audit(name, call.arguments_json, "tool_error")
            result, outcome = error(f"could not read the arguments: {exc}"), "malformed"
        else:
            if case.agent != handed_from:
                result = dict(team.NOT_RUN)
            elif name not in offered:
                env.audit(call.name, call.arguments_json, "tool_error")
                result = error(f"there is no tool called {call.name}")
            elif name in MEMORY_TOOLS:
                result = run_memory_tool(case.memory, env.case_id, name, args)
            elif name == READ_REFERENCE:
                result = read_reference(args)
            elif name == team.TRANSFER:
                result = _transfer(case, index, args)
            elif objected := _check(case, request, index, call, name, today):
                result, outcome = objected, "objected"
            elif _pauses(case, name):
                raise Paused(index, tuple(calls[position:]))
            elif refused := finish.before_tool(env, arm, name, args):
                result = refused
            elif case.mcp is not None and name in case.mcp.owner:
                result = case.mcp.call(name, args)
                result = finish.after_tool(env, arm, name, result)
            else:
                result = run_tool(env, case.kb, case.rules, name, args, case.runner)
                result = finish.after_tool(env, arm, name, result)
        outcome = outcome or _outcome(result)
        text = rename_in_text(json.dumps(result, ensure_ascii=False, default=str), arm.descriptions)
        case.events.append(
            ToolEvent(
                turn=index,
                call_id=call.call_id,
                name=name,
                arguments_json=call.arguments_json,
                result_json=text,
                outcome=outcome,
            )
        )
        case.history.append(tool_result(call, text, is_error="error" in result))
        if arm.errors == "raised" and "error" in result:
            return True
    if arm.team == "brief" and case.agent != handed_from:
        note = str(case.handoffs[-1]["note"])
        case.history[:] = [team.brief(handed_from, note, team.header(case.history[0]))]
    return False


def _mcp_tools(case: _Case, direct: tuple[ToolSpec, ...]) -> tuple[ToolSpec, ...]:
    """E14: list Halvard's tools from its two MCP servers and offer them in the arm's order.
    Tools no server holds (memory, the policy reference, code) stay direct."""
    arm = case.arm
    case.mcp = open_route(
        case.env, case.kb, case.rules, ("records", "actions"), arm.descriptions, arm.strict_schemas
    )
    return tuple(case.mcp.specs.get(t.name, t) for t in direct)


def _transfer(case: _Case, index: int, args: dict) -> dict[str, object]:
    """E13: hand the case to another agent of the team, from the next request on."""
    target, result = team.transfer(case.agent, args)
    case.env.audit(team.TRANSFER, json.dumps(args), "ok" if target else "tool_error")
    if target is not None:
        note = str(args["note"]).strip()
        case.handoffs.append({"turn": index, "from": case.agent, "to": target, "note": note})
        case.agent = target
    return result


def _pauses(case: _Case, name: str) -> bool:
    """Whether this call pauses the case: an approval request, unless the case has just
    resumed at this very call."""
    if not (case.arm.pause_for_approval and name == APPROVAL):
        return False
    if case.resuming:
        case.resuming = False
        return False
    return True


APPROVAL = "request_approval"


def _check(case: _Case, request, index: int, call, name: str, today: str) -> dict | None:
    """E4's reflect pattern: the objection to a write action, or None to let it run."""
    if case.arm.pattern != "reflect" or name not in WRITE_TOOLS or request is None:
        return None
    key = check_key(name, call.arguments_json)
    if key in case.checked:
        return None
    case.checked.add(key)
    result = case.call(check_request(request, case.history, call, today), index, "check")
    verdict = read_check(result)
    return None if verdict.ok else objection(verdict.problem)


def _outcome(result: dict[str, object]) -> Literal["ok", "tool_error", "blocked"]:
    if "error" not in result:
        return "ok"
    return "blocked" if str(result["error"]).startswith("blocked by the harness") else "tool_error"


def _end_state(env: CaseEnv) -> dict[str, list[dict[str, object]]]:
    state = {table: env.rows(f"SELECT * FROM {table}") for table in WRITE_TABLES}  # noqa: S608
    state["visit_slots"] = env.rows(
        "SELECT v.serial, s.region, s.starts FROM service_visits v"
        " JOIN service_slots s ON s.slot_id = v.slot_id"
    )
    return state
