from operator import add
from typing import Annotated, Any, Literal, TypedDict

# Statuses returned to callers. "awaiting_approval" is reported while interrupted.
WorkflowStatus = Literal[
    "running",
    "awaiting_approval",
    "completed",
    "completed_with_errors",
    "needs_more_investigation",
    "rejected",
    "failed",
]


class WorkflowState(TypedDict, total=False):
    """Checkpointed state. Values must stay JSON-serialisable."""

    incident_id: str
    trace_id: str
    thread_id: str
    # Trusted ExecutionContext of the requesting user (tenant, user, roles).
    context: dict[str, Any]
    status: str
    error: str | None

    investigation: dict[str, Any]
    tool_calls: Annotated[list[dict[str, Any]], add]

    retrieval_round: int
    retrieval_plan: dict[str, Any]
    retrieved_items: list[dict[str, Any]]
    retrieval_evaluation: dict[str, Any]
    retrieval_context: str

    diagnosis: dict[str, Any]
    diagnosis_errors: list[str]
    diagnosis_attempts: int

    remediation_plan: dict[str, Any]
    approval: dict[str, Any]
    action_results: list[dict[str, Any]]

    usage: dict[str, Any]
