from uuid import uuid4

from aegis.api.job_models import InvestigationJob
from langgraph.types import Command


class JobService:

    def __init__(self):
        # In production, the job service should use persistent storage, not a Python dictionary.
        self.jobs: dict[str, InvestigationJob] = {}

    def create_job(
        self,
        incident_id: str,
    ) -> InvestigationJob:

        job = InvestigationJob(
            job_id=str(uuid4()),
            incident_id=incident_id,
        )
        job.workflow_version = "aegis-v1"
        job.workflow_thread_id = "Incident-" + incident_id

        self.jobs[job.job_id] = job

        return job

    def get_job(
        self,
        job_id: str,
    ) -> InvestigationJob | None:

        return self.jobs.get(job_id)

    def update_job(
        self,
        job_id: str,
        **updates,
    ) -> InvestigationJob:

        job = self.jobs[job_id]

        updated_job = job.model_copy(
            update=updates
        )

        self.jobs[job_id] = updated_job

        return updated_job

    

    async def submit_approval(
        workflow,
        thread_id: str,
        approved: bool,
        reviewer_id: str,
    ):

        config = {
            "configurable": {
                "thread_id": thread_id
            }
        }

        result = await workflow.ainvoke(
            Command(
                resume={
                    "approved": approved,
                    "approved_by": reviewer_id,
                }
            ),
            config=config,
        )

        return result