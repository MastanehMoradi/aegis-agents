import pytest

from src.aegis.workflow.models import WorkflowRecord
from src.aegis.workflow.repository import WorkflowRepository
from src.aegis.workflow.service import WorkflowService


def test_workflow_can_pause_and_resume(tmp_path):
    repository = WorkflowRepository(
        str(tmp_path / "workflows.db")
    )
    service = WorkflowService(repository)

    record = service.create(
        WorkflowRecord(
            trace_id="trace-1",
            incident_id="INC-4821",
        )
    )

    service.transition(record.workflow_id, "running")

    paused = service.transition(
        record.workflow_id,
        "awaiting_approval",
        pending_approval_id="approval-123",
    )

    assert paused.status == "awaiting_approval"
    assert paused.pending_approval_id == "approval-123"

    # Simulate loading the workflow again from persistent storage.
    recovered = service.get(record.workflow_id)

    assert recovered.status == "awaiting_approval"
    assert recovered.pending_approval_id == "approval-123"

    resumed = service.transition(
        record.workflow_id,
        "running",
        last_result={"success": True},
    )

    assert resumed.status == "running"
    assert resumed.pending_approval_id is None


def test_completed_workflow_cannot_resume(tmp_path):
    repository = WorkflowRepository(
        str(tmp_path / "workflows.db")
    )
    service = WorkflowService(repository)

    record = service.create(
        WorkflowRecord(
            trace_id="trace-2",
            incident_id="INC-1001",
        )
    )

    service.transition(record.workflow_id, "running")
    service.transition(record.workflow_id, "completed")

    with pytest.raises(ValueError):
        service.transition(record.workflow_id, "running")