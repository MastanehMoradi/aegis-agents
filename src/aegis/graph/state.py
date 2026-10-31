from typing import Any, Literal, TypedDict

WorkflowStatus = Literal[
    "started",
    "needs_more_investigation",
    "awaiting_approval",
    "completed",
]


class MultiAgentState(TypedDict, total=False):
    # Workflow identity
    incident_id: str
    trace_id: str

    # Agent outputs, stored as JSON-serialisable dicts
    investigation: dict[str, Any]
    diagnosis: dict[str, Any]
    remediation_plan: dict[str, Any]

    # Workflow control
    current_agent: str
    status: WorkflowStatus
    approval_required: bool
