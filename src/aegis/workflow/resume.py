from src.aegis.security.approval_service import ApprovalService
from src.aegis.security.execution_service import ExecutionService
from src.aegis.workflow.service import WorkflowService


def decide_and_resume_workflow(
    *,
    workflow_id: str,
    approval_id: str,
    approved: bool,
    authenticated_actor: str,
    workflow_service: WorkflowService,
    approval_service: ApprovalService,
    execution_service: ExecutionService,
) -> dict:
    workflow = workflow_service.get(workflow_id)

    if workflow.status != "awaiting_approval":
        raise ValueError("Workflow is not awaiting approval.")

    if workflow.pending_approval_id != approval_id:
        raise PermissionError(
            "Approval does not belong to this pending workflow."
        )

    # Record the human decision.
    approval_service.decide(
        approval_id,
        approved=approved,
        actor=authenticated_actor,
    )

    if not approved:
        workflow_service.transition(
            workflow_id,
            "rejected",
        )
        return {
            "status": "rejected",
            "workflow_id": workflow_id,
        }

    # Execute only the action associated with this approval.
    outcome = execution_service.resume_approved(approval_id)

    if outcome.status != "completed":
        workflow_service.transition(
            workflow_id,
            "failed",
            last_error=outcome.error or outcome.message,
        )
        return {
            "status": "failed",
            "workflow_id": workflow_id,
            "message": outcome.message,
        }

    # The approved action succeeded. The investigation can continue.
    workflow_service.transition(
        workflow_id,
        "running",
        last_result=outcome.result,
    )

    return {
        "status": "resumed",
        "workflow_id": workflow_id,
        "tool_result": outcome.result,
    }