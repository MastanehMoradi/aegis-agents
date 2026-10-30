from typing import Any, Literal

from aegis.workflow.service import WorkflowService
from pydantic import BaseModel, Field

from src.aegis.security.approval import ApprovalRequest
from src.aegis.security.approval_service import ApprovalService
from src.aegis.tools.registry import ToolRegistry
from src.aegis.agent.planning import create_incident_plan
from src.aegis.agent.trace import new_trace_id
from src.aegis.workflow.models import WorkflowRecord


class ExecutionOutcome(BaseModel):
    status: Literal[
        "completed",
        "approval_required",
        "rejected",
    ]
    tool_name: str
    result: dict[str, Any] | None = None
    approval_id: str | None = None
    message: str
    error: str | None = None


class ExecutionService:
    """Coordinates tool execution with human approval."""

    APPROVAL_REQUIRED_RISKS = {"medium", "high"}

    def __init__(
        self,
        registry: ToolRegistry,
        approvals: ApprovalService,
    ) -> None:
        self._registry = registry
        self._approvals = approvals

    def execute(
        self,
        *,
        tool_name: str,
        arguments: dict[str, Any],
        trace_id: str,
        reason: str,
        evidence: list[str] | None = None,
    ) -> ExecutionOutcome:
        tool = self._registry.get(tool_name)


        plan = create_incident_plan("INC-4821")

        workflow = WorkflowService.create(
            WorkflowRecord(
                trace_id=new_trace_id(),
                incident_id="INC-4821",
                plan=plan.model_dump(mode="json"),
            )
        )

        workflow = WorkflowService.transition(
            workflow.workflow_id,
            "running",
        )

        # Validate before creating an approval request.
        validated = tool.argument_model.model_validate(arguments)
        safe_arguments = validated.model_dump(mode="json")

        if tool.risk in self.APPROVAL_REQUIRED_RISKS:
            request = self._approvals.create(
                ApprovalRequest(
                    trace_id=trace_id,
                    action=tool_name,
                    arguments=safe_arguments,
                    reason=reason,
                    evidence=evidence or [],
                )
            )

            return ExecutionOutcome(
                status="approval_required",
                tool_name=tool_name,
                approval_id=request.approval_id,
                message=(
                    f"Tool '{tool_name}' requires human approval. "
                    "It has not been executed."
                ),
            )

        # Low-risk tools go through the existing registry and its policy.
        result = self._registry.execute(
            tool_name,
            safe_arguments,
        )

        return ExecutionOutcome(
            status="completed",
            tool_name=tool_name,
            result=result,
            message=f"Tool '{tool_name}' completed.",
        )



    def resume_approved(
        self,
        approval_id: str,
    ) -> ExecutionOutcome:
        request = self._approvals.get(approval_id)

        if request.status == "rejected":
            return ExecutionOutcome(
                status="rejected",
                tool_name=request.action,
                approval_id=approval_id,
                message="The requested action was rejected.",
            )

        # Claim the exact approved action and arguments.
        claimed = self._approvals.claim_for_execution(
            approval_id,
            expected_action=request.action,
            expected_arguments=request.arguments,
        )

        try:
            # Registry still validates arguments and checks policy.
            result = self._registry.execute(
                claimed.action,
                claimed.arguments,
                approval_granted=True,
            )
        except Exception as exc:
            self._approvals.finish_execution(
                approval_id,
                succeeded=False,
            )

            return ExecutionOutcome(
                status="failed",
                tool_name=claimed.action,
                approval_id=approval_id,
                message="The approved tool execution failed.",
                error=str(exc),
            )

        self._approvals.finish_execution(
            approval_id,
            succeeded=True,
        )

        return ExecutionOutcome(
            status="completed",
            tool_name=claimed.action,
            approval_id=approval_id,
            result=result,
            message="The approved action completed.",
        )