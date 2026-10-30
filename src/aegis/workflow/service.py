from src.aegis.workflow.models import (
    WorkflowRecord,
    WorkflowStatus,
)
from src.aegis.workflow.repository import WorkflowRepository


ALLOWED_TRANSITIONS: dict[str, set[str]] = {
    "created": {"running", "cancelled"},
    "running": {
        "awaiting_approval",
        "completed",
        "failed",
        "cancelled",
    },
    "awaiting_approval": {
        "running",
        "rejected",
        "failed",
        "cancelled",
    },
    "completed": set(),
    "rejected": set(),
    "failed": set(),
    "cancelled": set(),
}


class WorkflowService:
    def __init__(self, repository: WorkflowRepository) -> None:
        self._repository = repository

    def create(self, record: WorkflowRecord) -> WorkflowRecord:
        return self._repository.create(record)

    def get(self, workflow_id: str) -> WorkflowRecord:
        return self._repository.get(workflow_id)

    def transition(
        self,
        workflow_id: str,
        new_status: WorkflowStatus,
        *,
        pending_approval_id: str | None = None,
        last_result: dict | None = None,
        last_error: str | None = None,
        current_step_index: int | None = None,
    ) -> WorkflowRecord:
        current = self._repository.get(workflow_id)

        if new_status not in ALLOWED_TRANSITIONS[current.status]:
            raise ValueError(
                f"Invalid workflow transition: "
                f"{current.status} -> {new_status}"
            )

        if new_status == "awaiting_approval":
            if not pending_approval_id:
                raise ValueError(
                    "An approval ID is required when pausing."
                )

        updated = current.model_copy(
            update={
                "status": new_status,
                "pending_approval_id": (
                    pending_approval_id
                    if new_status == "awaiting_approval"
                    else None
                ),
                "last_result": last_result,
                "last_error": last_error,
                "current_step_index": (
                    current_step_index
                    if current_step_index is not None
                    else current.current_step_index
                 ),
            }
        )

        return self._repository.save(
            updated,
            expected_version=current.version,
        )

    def list_awaiting_approval(self) -> list[WorkflowRecord]:
        return self._repository.list_awaiting_approval()