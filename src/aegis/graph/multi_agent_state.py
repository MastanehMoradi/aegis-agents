from typing import TypedDict, Any


class MultiAgentState(TypedDict, total=False):

    # Workflow identity
    incident_id: str
    trace_id: str

    # Agent outputs
    investigation: dict[str, Any]
    diagnosis: dict[str, Any]
    remediation_plan: dict[str, Any]

    # Workflow control
    current_agent: str
    status: str
    error: str | None

    # Approval information
    approval_required: bool
    approval_id: str | None