from typing import Any, Literal, TypedDict

WorkflowStatus = Literal[
    "started",
    "needs_more_investigation",
    "awaiting_approval",
    "completed",
]


class MultiAgentState(TypedDict, total=False):
    incident_id: str
    trace_id: str
    investigation: dict[str, Any]
    diagnosis: dict[str, Any]
    remediation_plan: dict[str, Any]
    current_agent: str
    status: str
    error: str | None
    approval_required: bool
    approval_id: str | None
    historical_memories: list[dict[str, Any]]
    retrieval_plan: dict
    retrieved_items: list[dict]
    retrieval_round: int
    retrieval_evaluation: dict
    diagnosis_evaluation: dict[str, Any]
    diagnosis_validation_errors: list[str]
    diagnosis_revision_count: int
