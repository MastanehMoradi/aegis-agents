from operator import add
from typing import Annotated, Any, Literal, TypedDict

from aegis.llm.schemas import LLMResponse
from aegis.tenancy.context import TenantContext

WorkflowStatus = Literal[
    "started",
    "needs_more_investigation",
    "awaiting_approval",
    "completed",
]


def merge_specialist_findings(
    existing: list[dict],
    incoming: list[dict],
) -> list[dict]:

    merged = {
        item["task_id"]: item
        for item in existing
    }

    for item in incoming:
        merged[item["task_id"]] = item

    return list(merged.values())


class MultiAgentState(TypedDict, total=False):
    tenant_id: str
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
    approval_decision: dict[str, Any]
    historical_memories: list[dict[str, Any]]
    retrieval_plan: dict
    retrieved_items: Annotated[list[dict], add]
    retrieval_round: int
    retrieval_evaluation: dict
    diagnosis_evaluation: dict[str, Any]
    diagnosis_validation_errors: list[str]
    diagnosis_revision_count: int
    tool_request: dict[str, Any] | None
    tool_result: dict[str, Any] | None
    specialist_findings: Annotated[
        list[dict],
        merge_specialist_findings,
        ]
    specialist_task: dict
    # Tool calling fields
    tenant_context: TenantContext
    authenticated_role: str
    messages: list
    available_tools: list
    llm_response: LLMResponse
    tool_results: list
    tool_iteration: int
    max_tool_iterations: int
