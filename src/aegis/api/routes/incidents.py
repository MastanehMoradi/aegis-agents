from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, status

from aegis.api.dependencies import (
    get_workflow,
    get_incident_store,
)
from aegis.api.schemas import (
    IncidentCreateRequest,
    IncidentResponse,
    InvestigationResponse,
)
from uuid import uuid4

from fastapi import (
    APIRouter,
    BackgroundTasks,
    Depends,
    HTTPException,
    status,
    Request,
)

from aegis.api.schemas import IncidentResponse

router = APIRouter(prefix="/incidents", tags=["Incidents"])


@router.post("/{incident_id}/investigate",
             status_code=status.HTTP_202_ACCEPTED)
async def investigate_incident(
    incident_id: str,
    background_tasks: BackgroundTasks,
    request: Request,
):

    incident_store = request.app.state.incident_store
    job_service = request.app.state.job_service
    job_runner = request.app.state.job_runner

    incident_record = incident_store.get(incident_id)

    if incident_record is None:
        raise HTTPException(
            status_code=404,
            detail="Incident not found",
        )

    job = job_service.create_job(incident_id)

    trace_id = str(uuid4())

    background_tasks.add_task(
        job_runner.run,
        job.job_id,
        incident_id,
        trace_id,
    )

    return {
        "job_id": job.job_id,
        "incident_id": incident_id,
        "status": "pending",
        "message": "Investigation accepted",
    }



@router.get("/jobs/{job_id}")
async def get_job_status(request: Request, job_id: str):

    job_service = request.app.state.job_service

    job = job_service.get_job(job_id)

    if job is None:
        raise HTTPException(
            status_code=404,
            detail="Job not found",
        )

    return job


@router.post(
    "",
    response_model=IncidentResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_incident(
    request: IncidentCreateRequest,
    store: dict = Depends(get_incident_store),
):
    if request.incident_id in store:
        raise HTTPException(
            status_code=409,
            detail="Incident already exists",
        )

    store[request.incident_id] = {
        "incident": request.model_dump(),
        "status": "created",
        "result": None,
    }

    return IncidentResponse(
        incident_id=request.incident_id,
        status="created",
        message="Incident created successfully",
    )


@router.get("/{incident_id}")
async def get_incident(
    incident_id: str,
    store: dict = Depends(get_incident_store),
):
    incident = store.get(incident_id)

    if incident is None:
        raise HTTPException(
            status_code=404,
            detail="Incident not found",
        )

    return {
        "incident_id": incident_id,
        "status": incident["status"],
        "result": incident["result"],
    }


# @router.post(
#     "/{incident_id}/investigate",
#     response_model=InvestigationResponse,
# )
# async def investigate_incident(
#     incident_id: str,
#     store: dict = Depends(get_incident_store),
#     workflow=Depends(get_workflow),
# ):
#     incident_record = store.get(incident_id)

#     if incident_record is None:
#         raise HTTPException(
#             status_code=404,
#             detail="Incident not found",
#         )

#     if incident_record["status"] == "investigating":
#         raise HTTPException(
#             status_code=409,
#             detail="Incident investigation is already running",
#         )

#     trace_id = str(uuid4())

#     incident_record["status"] = "investigating"

#     # Adapt this initial state to the exact input contract
#     # expected by your existing LangGraph workflow.
#     initial_state = {
#         "incident_id": incident_id,
#         "trace_id": trace_id,
#         "incident": incident_record["incident"],
#     }

#     try:
#         result = await workflow.ainvoke(initial_state)

#         incident_record["status"] = "completed"
#         incident_record["result"] = result

#         return InvestigationResponse(
#             incident_id=incident_id,
#             status="completed",
#             diagnosis=result.get("diagnosis"),
#         )

#     except Exception:
#         incident_record["status"] = "failed"

#         # Log the exception internally; do not expose its
#         # details or stack trace to the API client.
#         raise HTTPException(
#             status_code=500,
#             detail="Incident investigation failed",
#         )