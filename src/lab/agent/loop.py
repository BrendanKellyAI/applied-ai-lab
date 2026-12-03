"""The agent loop: the model asks for tools, code runs them, results go back, until done.

Stops when every appliance in the case is closed, when the model answers without asking for a
tool, or when a cap is hit (turns, tool calls, input tokens), which leaves the case unresolved
with the cap named. In E3's crash arm, a tool error also ends the run. E4's plan and check calls
(`lab.agent.patterns`) are recorded as turns of their own, with `step` naming them, and count
towards the input token cap but not the turn cap.
"""

import json
from dataclasses import dataclass, field
from typing import Literal

from pydantic import BaseModel, ConfigDict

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
from lab.providers.messages import Message, ToolCall, tool_result, user

StopReason = Literal[
    "closed",
    "no_tool_call",
    "cap_turns",
    "cap_tool_calls",
    "cap_tokens",
    "crash",
    "length",
    "rejected",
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
    the agent's code in `runner` (a Docker container unless a test passes a stub)."""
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
    try:
        stop = _drive(case, base, system, caps, facts.case_id, today, names)
    except InvalidRequestError:
        # The provider refused a request (a moderation flag): the case ends unresolved.
        stop = "rejected"
    run = CaseRun(
        case_id=facts.case_id,
        arm=arm.name,
        repeat=repeat,
        stop_reason=stop,
        turns=tuple(case.turns),
        events=tuple(case.events),
        end_state=_end_state(env),
        sandbox_runs=tuple(env.state.sandbox_runs),
    )
    env.db.close()
    if memory is not None:
        run = _remember_case(case, base, message, run)
    return run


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
    base: GenerationRequest,
    system: str,
    caps: Caps,
    case_id: str,
    today: str,
    names: str,
) -> StopReason:
    arm, env = case.arm, case.env
    if arm.pattern == "plan_execute":
        plan = case.call(plan_request(base, case.history[0], today, names), 0, "plan")
        system = f"{system}\nYOUR PLAN\n{plan.text.strip()}\n"
    replanned = False
    stop: StopReason = "cap_turns"
    original = case.history[0]
    for index in range(caps.max_turns):
        env.state.turn = index
        metadata = {"case_id": case_id, "arm": arm.name, "turn": str(index)}
        if arm.context == "compact" and needs_compacting(case.history, arm.history_budget):
            ask = compact_request(base, case.history, today, index)
            pad = case.call(ask, index, "compact")
            case.history[:] = compacted(original, pad.text)
        shown = case.history
        if arm.context == "truncate":
            shown = truncated(case.history, arm.history_budget)
        request = base.model_copy(
            update={"system": system, "messages": tuple(shown), "metadata": metadata}
        )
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
        before = len(case.events)
        if _run_calls(case, request, index, result.tool_calls, today):
            stop = "crash"
            break
        if env.all_closed():
            stop = "closed"
            break
        failed = any(e.outcome != "ok" for e in case.events[before:])
        if arm.pattern == "plan_execute" and failed and not replanned:
            replanned = True
            ask = replan_request(request, case.history, today, names)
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


def _run_calls(case: _Case, request: GenerationRequest, index: int, calls, today: str) -> bool:
    """Run each call and append its result. True if the run must stop (crash arm)."""
    arm, env = case.arm, case.env
    names = real_names(arm.descriptions)
    for call in calls:
        name = names.get(call.name, call.name)
        outcome = None
        try:
            args = call.arguments()
        except ValueError as exc:
            env.audit(name, call.arguments_json, "tool_error")
            result, outcome = error(f"could not read the arguments: {exc}"), "malformed"
        else:
            if name not in offered_tools(arm):
                env.audit(call.name, call.arguments_json, "tool_error")
                result = error(f"there is no tool called {call.name}")
            elif name in MEMORY_TOOLS:
                result = run_memory_tool(case.memory, env.case_id, name, args)
            elif name == READ_REFERENCE:
                result = read_reference(args)
            elif objected := _check(case, request, index, call, name, today):
                result, outcome = objected, "objected"
            else:
                result = run_tool(env, case.kb, case.rules, name, args, case.runner)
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
    return False


def _check(case: _Case, request, index: int, call, name: str, today: str) -> dict | None:
    """E4's reflect pattern: the objection to a write action, or None to let it run."""
    if case.arm.pattern != "reflect" or name not in WRITE_TOOLS:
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
