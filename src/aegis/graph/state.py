from typing import Any, Annotated, TypedDict
from operator import add


class AegisGraphState(TypedDict, total=False):

    # Input
    incident_id: str
    trace_id: str

    # Investigation
    investigation: dict[str, Any]

    # Diagnosis
    diagnosis: dict[str, Any]

    # Planning
    remediation_plan: dict[str, Any]

    # Approval
    approval_required: bool
    approval_decision: dict[str, Any] | None

    # Execution
    execution_result: dict[str, Any] | None

    investigation_attempts: int
    max_investigation_attempts: int

    additional_evidence_needed: list[str]

    investigation_history: Annotated[
        list[dict[str, Any]],
         add,
        ] 

    # Workflow outcome
    status: str
    error: str | None




from typing import Annotated
from typing_extensions import TypedDict
from langgraph.graph.message import add_messages


class InvestigationLoopState(TypedDict):
    messages: Annotated[list, add_messages]
    tool_call_count: int




from typing import TypedDict, Any
from langgraph.graph import StateGraph, START, END
from langgraph.types import Send
import operator
from typing import Annotated


class ParallelState(TypedDict, total=False):
    incident_id: str
    service_name: str
    results: Annotated[list[dict], operator.add]

class InvestigationTask(TypedDict):
    incident_id: str
    service_name: str
    task_type: str


# Send is used for parallel dispatch of investigation tasks to different components
def dispatch_investigations(state):

    return [
        Send(
            "investigate_component",
            {
                "incident_id": state["incident_id"],
                "service_name": state["service_name"],
                "task_type": task_type,
            },
        )
        for task_type in ["logs", "metrics", "database"]
    ]