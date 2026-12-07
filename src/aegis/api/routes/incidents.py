from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, status

from aegis.api.auth import get_principal
from aegis.api.dependencies import get_container, get_jobs, get_runner
from aegis.api.jobs import InvestigationJob, JobRunner, JobService
from aegis.api.schemas import IncidentCreateRequest, IncidentResponse
from aegis.bootstrap import Container
from aegis.security.context import ExecutionContext
from aegis.tools.builtin import Incident

router = APIRouter(tags=["incidents"])

OPERATOR_ROLES = {"incident_operator"}
VIEWER_ROLES = {"incident_viewer", "incident_operator", "incident_approver"}


def _require(principal: ExecutionContext, roles: set[str]) -> None:
    if not principal.roles & roles:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Insufficient role")


@router.post("/incidents", response_model=IncidentResponse, status_code=status.HTTP_201_CREATED)
async def create_incident(
    body: IncidentCreateRequest,
    principal: ExecutionContext = Depends(get_principal),
    container: Container = Depends(get_container),
):
    _require(principal, OPERATOR_ROLES)
    try:
        incident = container.incidents.add(principal.tenant_id, Incident(**body.model_dump()))
    except ValueError:
        raise HTTPException(status.HTTP_409_CONFLICT, "Incident already exists") from None
    return incident.model_dump()


@router.get("/incidents/{incident_id}", response_model=IncidentResponse)
async def get_incident(
    incident_id: str,
    principal: ExecutionContext = Depends(get_principal),
    container: Container = Depends(get_container),
):
    _require(principal, VIEWER_ROLES)
    incident = container.incidents.get(principal.tenant_id, incident_id)
    if incident is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Incident not found")
    return incident.model_dump()


@router.post(
    "/incidents/{incident_id}/investigations",
    response_model=InvestigationJob,
    status_code=status.HTTP_202_ACCEPTED,
)
async def start_investigation(
    incident_id: str,
    background_tasks: BackgroundTasks,
    principal: ExecutionContext = Depends(get_principal),
    container: Container = Depends(get_container),
    jobs: JobService = Depends(get_jobs),
    runner: JobRunner = Depends(get_runner),
):
    _require(principal, OPERATOR_ROLES)
    if container.incidents.get(principal.tenant_id, incident_id) is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Incident not found")

    job = jobs.create(principal, incident_id)
    background_tasks.add_task(runner.start, job, principal)
    return job


@router.get("/jobs/{job_id}", response_model=InvestigationJob)
async def get_job(
    job_id: str,
    principal: ExecutionContext = Depends(get_principal),
    jobs: JobService = Depends(get_jobs),
):
    _require(principal, VIEWER_ROLES)
    job = jobs.get(job_id, principal.tenant_id)
    if job is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Job not found")
    return job
