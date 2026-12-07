from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, status
from fastapi.responses import JSONResponse

from aegis.api.auth import get_principal
from aegis.api.dependencies import get_container, get_jobs, get_runner
from aegis.api.jobs import JobRunner, JobService
from aegis.api.schemas import ApprovalDecisionRequest
from aegis.approvals.models import ApprovalRequest
from aegis.approvals.service import ApprovalError, ApprovalNotFoundError
from aegis.bootstrap import Container
from aegis.security.context import ExecutionContext

router = APIRouter(prefix="/approvals", tags=["approvals"])


@router.get("/{approval_id}", response_model=ApprovalRequest)
async def get_approval(
    approval_id: str,
    principal: ExecutionContext = Depends(get_principal),
    container: Container = Depends(get_container),
):
    try:
        return container.approvals.get(approval_id, principal.tenant_id)
    except ApprovalNotFoundError:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Approval not found") from None


@router.post("/{approval_id}/decision", response_model=ApprovalRequest)
async def decide_approval(
    approval_id: str,
    body: ApprovalDecisionRequest,
    background_tasks: BackgroundTasks,
    principal: ExecutionContext = Depends(get_principal),
    container: Container = Depends(get_container),
    jobs: JobService = Depends(get_jobs),
    runner: JobRunner = Depends(get_runner),
):
    try:
        decided = container.approvals.decide(
            approval_id=approval_id,
            tenant_id=principal.tenant_id,
            reviewer_id=principal.user_id,
            reviewer_roles=principal.roles,
            approved=body.approved,
            comment=body.comment,
        )
    except ApprovalNotFoundError:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Approval not found") from None
    except PermissionError as exc:
        raise HTTPException(status.HTTP_403_FORBIDDEN, str(exc)) from None
    except ApprovalError as exc:
        request = container.approvals.get(approval_id, principal.tenant_id)
        job = jobs.find_by_thread(request.thread_id)
        if request.status == "EXPIRED" and job is not None and job.status == "awaiting_approval":
            # Let the paused workflow observe the expiry and finish as rejected.
            background_tasks.add_task(runner.resume, job)
        return JSONResponse(
            status_code=status.HTTP_409_CONFLICT,
            content={"detail": str(exc)},
            background=background_tasks,
        )

    job = jobs.find_by_thread(decided.thread_id)
    if job is not None:
        background_tasks.add_task(runner.resume, job)

    return decided
