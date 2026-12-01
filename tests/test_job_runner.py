import pytest

from aegis.api.job_service import JobService
from aegis.api.job_runner import InvestigationJobRunner


class FakeWorkflow:

    async def ainvoke(self, state):
        return {
            "incident_id": state["incident_id"],
            "diagnosis": {
                "suspected_root_cause": "Database timeout"
            },
        }


@pytest.mark.asyncio
async def test_job_runner_completes_successfully():

    job_service = JobService()

    incident_store = {
        "INC-4821": {
            "incident": {
                "incident_id": "INC-4821",
                "service_name": "payment-service",
            }
        }
    }

    runner = InvestigationJobRunner(
        workflow=FakeWorkflow(),
        job_service=job_service,
        incident_store=incident_store,
    )

    job = job_service.create_job("INC-4821")

    await runner.run(
        job_id=job.job_id,
        incident_id="INC-4821",
        trace_id="trace-123",
    )

    result = job_service.get_job(job.job_id)

    assert result.status == "completed"
    assert result.result["diagnosis"]["suspected_root_cause"] == (
        "Database timeout"
    )