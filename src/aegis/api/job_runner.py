from datetime import datetime, timezone

from aegis.api.job_service import JobService
from langgraph.types import Command

from aegis.approvals.models import ApprovalRequest


class InvestigationJobRunner:

    def __init__(
        self,
        workflow,
        job_service: JobService,
        incident_store: dict,
    ):
        self.workflow = workflow
        self.job_service = job_service
        self.incident_store = incident_store

    async def run(
        self,
        job_id: str,
        incident_id: str,
        trace_id: str,
    ):

        self.job_service.update_job(
            job_id,
            status="running",
        )

        try:
            incident_record = self.incident_store[incident_id]

            initial_state = {
                "incident_id": incident_id,
                "trace_id": trace_id,
                "incident": incident_record["incident"],
            }

            config = {
                "configurable": {
                    "thread_id": self.job_service.get_job(job_id).workflow_thread_id
                }
            }

            result = await self.workflow.ainvoke(
                initial_state,
                config=config,
            )
            # result = await self.workflow.ainvoke(
            #     initial_state
            # )

            self.job_service.update_job(
                job_id,
                status="completed",
                result=result,
                completed_at=datetime.now(timezone.utc),
            )

        except Exception:
            self.job_service.update_job(
                job_id,
                status="failed",
                error="Investigation execution failed",
                completed_at=datetime.now(timezone.utc),
            )

            # Log the exception internally using your
            # existing logging/observability implementation.
    

    async def approve_request(
        approval_id: str,
        current_user: AuthenticatedUser,
    ):

        approval = approval_service.get_request(
            approval_id=approval_id,
            tenant_id=current_user.tenant_id,
        )

        authorization_service.require_permission(
            user=current_user,
            permission="incident:approve",
        )

        if approval.status != "PENDING":
            raise InvalidApprovalState()

        updated = approval_service.approve(
            approval_id=approval_id,
            reviewer_id=current_user.user_id,
            tenant_id=current_user.tenant_id,
        )

        # Resume the corresponding LangGraph workflow.
        ...





    # a separate API endpoint, for example: POST /incidents/jobs/{job_id}/approve
    async def resume_after_approval(
        workflow,
        job,
        approval_decision,
    ):

        config = {
            "configurable": {
                "thread_id": job.workflow_thread_id
            }
        }

        result = await workflow.ainvoke(
            Command(
                resume=approval_decision
            ),
            config=config,
        )

        return result


    async def execute_approved_action(
        approval: ApprovalRequest,
    ):

        idempotency_key = (
            f"{approval.tenant_id}:"
            f"{approval.incident_id}:"
            f"{approval.approval_id}"
        )

        existing = execution_store.get(
            idempotency_key
        )

        if existing and existing.status == "SUCCEEDED":
            return existing.result

        result = await remediation_executor.execute(
            action=approval.action,
            parameters=approval.action_parameters,
            idempotency_key=idempotency_key,
        )

        execution_store.save(
            idempotency_key=idempotency_key,
            result=result,
        )

        return result