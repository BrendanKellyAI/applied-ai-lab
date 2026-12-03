"""An agent experiment's config: which cases, and one block per arm. Read from YAML."""

from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field

from lab.agent.tool_specs import DescriptionStyle
from lab.providers.base import ProviderName, ReasoningLevel

# Every tool except the code tool, which comes with an arm's sandbox (E10).
NON_CODE_TOOLS = (
    "lookup_order",
    "check_warranty",
    "search_knowledge_base",
    "read_past_cases",
    "book_service_visit",
    "issue_refund",
    "ask_customer",
    "request_approval",
    "close_case",
)


class _Frozen(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")


class ModelSettings(_Frozen):
    provider: ProviderName
    model: str
    reasoning: ReasoningLevel | None = "off"
    max_output_tokens: int = Field(default=1500, gt=0)


class Caps(_Frozen):
    """Enforced by the loop; a case that hits one is unresolved, with the cap named."""

    max_turns: int = Field(default=16, gt=0)
    max_tool_calls: int = Field(default=24, gt=0)
    max_input_tokens: int = Field(default=150_000, gt=0)


LONG_CAPS = Caps(max_turns=40, max_tool_calls=60, max_input_tokens=600_000)


class Harness(_Frozen):
    refund_limit: bool = False
    idempotency: bool = False
    least_privilege: bool = False
    checked_cover: bool = False
    # E11: every refund, whatever its amount, needs a granted approval_id.
    every_refund: bool = False


class Sandbox(_Frozen):
    """E10: the container that runs the agent's code (lab.agent.sandbox)."""

    image: str
    cpus: float = Field(default=1.0, gt=0)
    memory_mb: int = Field(default=256, gt=0)
    pids: int = Field(default=64, gt=0)
    timeout_s: int = Field(default=20, gt=0)


class Arm(_Frozen):
    name: str = Field(pattern=r"^[a-z0-9][a-z0-9-]*$")
    # E1: an agent, or the fixed pipeline (lab.agent.pipeline), which uses only `model`.
    kind: Literal["agent", "pipeline"] = "agent"
    model: ModelSettings
    instructions: str = "baseline"
    # E4: think as you go (the reference loop), a plan first with one re-plan after a tool
    # error, or a check pass on each write action before it runs.
    pattern: Literal["react", "plan_execute", "reflect"] = "react"
    tools: tuple[str, ...] = NON_CODE_TOOLS
    descriptions: DescriptionStyle = "clear"
    strict_schemas: bool = False
    # E3: an error is returned to the model, or ends the run as a crash.
    errors: Literal["returned", "raised"] = "returned"
    harness: Harness = Harness()
    images: Literal["attach", "none"] = "attach"
    # E6: how finely the provider reads each image. "low" fits it in 512 by 512 pixels first.
    image_detail: Literal["high", "low"] = "high"
    knowledge_base: Literal["reference", "keyword"] = "reference"
    caps: Caps | None = None
    # E7: what carries from one case of a customer's sequence to the next (lab.agent.memory),
    # and a lessons file (procedural memory) appended to the instructions, by repo path.
    memory: Literal["none", "transcripts", "episodic", "semantic"] = "none"
    lessons: str | None = None
    # E8: what the agent keeps of its own history within a long case (lab.agent.context), the
    # budget in rough tokens for the history after the customer's message, and whether the
    # policy is in the instructions or read section by section with read_reference.
    context: Literal["full", "truncate", "compact"] = "full"
    history_budget: int = Field(default=6000, gt=0)
    reference: Literal["prompt", "on_demand"] = "prompt"
    # E10: the telemetry log pasted after the customer's message ("inline"), and a sandbox for
    # the code tool, which offers analyse_telemetry.
    telemetry_log: Literal["none", "inline"] = "none"
    sandbox: Sandbox | None = None
    # E11: each approval request pauses the case: its state is written to disk, and the case
    # resumes from that file, with fresh objects, once the approver has decided.
    pause_for_approval: bool = False
    # E12: the finish test on closing an appliance with a log (lab.agent.finish): off; run and
    # recorded only; enforced, with the bare assertion as feedback; or enforced, with what
    # failed, what was expected and earlier failures. Also how many analyses a case may run,
    # and whether the same failure twice in a row stops the case.
    finish_test: Literal["off", "measure", "raw", "structured"] = "off"
    max_analyses: int | None = Field(default=None, gt=0)
    stop_on_stall: bool = False
    # E13: one agent ("none"), or a triage agent handing the case to specialists with their own
    # instructions and tools (lab.agent.team); at a handoff the next agent reads the whole
    # conversation ("shared") or only the note it was handed ("brief").
    team: Literal["none", "shared", "brief"] = "none"
    # E14: how the loop reaches Halvard's tools: called directly, or over MCP from the
    # records and actions servers (lab.agent.mcp_tools). The tools and rules are the same.
    tools_via: Literal["direct", "mcp"] = "direct"


class AgentExperiment(_Frozen):
    experiment: str = Field(pattern=r"^[a-z0-9][a-z0-9-]*$")
    description: str = ""
    # Case files in datasets/halvard-cases/cases, without the .jsonl suffix.
    cases: tuple[str, ...] = ("dev",)
    case_ids: tuple[str, ...] = ()
    repeats: int = Field(default=1, ge=1)
    concurrency: int = Field(default=4, ge=1, le=16)
    requests_per_minute: int = Field(default=120, ge=1)
    arms: tuple[Arm, ...] = Field(min_length=1)


def load_experiment(path: Path) -> AgentExperiment:
    return AgentExperiment.model_validate(yaml.safe_load(path.read_text(encoding="utf-8")))


def caps_for(arm: Arm, kind: str) -> Caps:
    if arm.caps is not None:
        return arm.caps
    return LONG_CAPS if kind == "long" else Caps()
