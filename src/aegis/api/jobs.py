"""Investigation jobs: the API runs workflows in the background and exposes their status."""

import logging
import threading
import uuid
from datetime import datetime, timezone

from pydantic import BaseModel, Field

from aegis.api.schemas import JobSummary
from aegis.security.context import ExecutionContext
from aegis.workflow.graph import IncidentWorkflow, WorkflowResult

logger = logging.getLogger(__name__)


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class InvestigationJob(BaseModel):
    job_id: str
    tenant_id: str
    incident_id: str
    requested_by: str
    thread_id: str
    status: str = "pending"
    approval_id: str | None = None
    summary: JobSummary | None = None
    error: str | None = None
    created_at: datetime = Field(default_factory=_utcnow)
    updated_at: datetime = Field(default_factory=_utcnow)


class JobService:
    """In-memory job store; use a database when running more than one replica."""

    def __init__(self) -> None:
        self._jobs: dict[str, InvestigationJob] = {}
        self._lock = threading.Lock()

    def create(self, context: ExecutionContext, incident_id: str) -> InvestigationJob:
        job_id = uuid.uuid4().hex
        job = InvestigationJob(
            job_id=job_id,
            tenant_id=context.tenant_id,
            incident_id=incident_id,
            requested_by=context.user_id,
            thread_id=f"{context.tenant_id}:{incident_id}:{job_id[:8]}",
        )
        with self._lock:
            self._jobs[job_id] = job
        return job

    def get(self, job_id: str, tenant_id: str) -> InvestigationJob | None:
        with self._lock:
            job = self._jobs.get(job_id)
        return job if job and job.tenant_id == tenant_id else None

    def find_by_thread(self, thread_id: str) -> InvestigationJob | None:
        with self._lock:
            return next((job for job in self._jobs.values() if job.thread_id == thread_id), None)

    def update(self, job_id: str, **changes) -> InvestigationJob:
        with self._lock:
            job = self._jobs[job_id].model_copy(update={**changes, "updated_at": _utcnow()})
            self._jobs[job_id] = job
            return job


class JobRunner:

    def __init__(self, workflow: IncidentWorkflow, jobs: JobService):
        self.workflow = workflow
        self.jobs = jobs

    async def start(self, job: InvestigationJob, context: ExecutionContext) -> None:
        self.jobs.update(job.job_id, status="running")
        result = await self.workflow.start(job.incident_id, context, thread_id=job.thread_id)
        self._store(job.job_id, result)

    async def resume(self, job: InvestigationJob) -> None:
        self.jobs.update(job.job_id, status="running")
        result = await self.workflow.resume(job.thread_id)
        self._store(job.job_id, result)

    def _store(self, job_id: str, result: WorkflowResult) -> None:
        state = result.state
        self.jobs.update(
            job_id,
            status=result.status,
            approval_id=result.approval_id,
            # Workflow errors are already redacted; never expose stack traces.
            error=result.error,
            summary=JobSummary(
                diagnosis=state.get("diagnosis"),
                remediation_plan=state.get("remediation_plan"),
                action_results=state.get("action_results", []),
                retrieved_item_ids=[item["item_id"] for item in state.get("retrieved_items", [])],
                usage=state.get("usage", {}),
            ),
        )
