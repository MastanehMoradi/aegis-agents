from fastapi import FastAPI

from aegis.api.routes.incidents import router as incidents_router
from fastapi import FastAPI

from aegis.api.job_service import JobService
from aegis.api.job_runner import InvestigationJobRunner


def create_app(workflow):

    app = FastAPI(
            title="Aegis Incident Response API",
            description="Autonomous AI incident investigation platform",
            version="1.0.0",
        )
    # Shared application dependencies
    app.state.workflow = workflow
    app.state.incident_store = {}

    app.state.job_service = JobService()

    # for workflow versioning
    # workflow = workflow_registry.get(
    #     job.workflow_version
    # )

    app.state.job_runner = InvestigationJobRunner(
        workflow=workflow,
        job_service=app.state.job_service,
        incident_store=app.state.incident_store,
    )

    return app

    @app.get("/health")
    async def health():
        return {
            "status": "healthy",
            "service": "aegis-agent",
        }