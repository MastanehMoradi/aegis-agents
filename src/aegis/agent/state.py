
from typing import Any, Literal

from pydantic import BaseModel, Field
from src.aegis.agent.evidence import EvidenceItem
from src.aegis.agent.planning import InvestigationPlan



class ToolExecutionRecord(BaseModel):
    tool_name: str
    arguments: dict[str, Any]
    result: dict[str, Any] | None = None
    status: Literal["success", "failed"]
    error: str | None = None


class AgentState(BaseModel):
    # What the agent is trying to accomplish
    goal: str

    # Current progress
    step_count: int = 0
    status: Literal[
        "running",
        "completed",
        "failed",
        "max_steps_reached",
    ] = "running"

    # Conversation/API context for the current run
    messages: list[Any] = Field(default_factory=list)

    # Structured investigation data
    observations: list[dict[str, Any]] = Field(
        default_factory=list
    )
    tool_history: list[ToolExecutionRecord] = Field(
        default_factory=list
    )
    errors: list[str] = Field(default_factory=list)

    evidence: list[EvidenceItem] = Field(default_factory=list)

    plan: InvestigationPlan | None = None

    # Final user-facing result
    final_answer: str | None = None
