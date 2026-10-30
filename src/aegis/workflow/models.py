from datetime import datetime, timezone
from typing import Any, Literal
from uuid import uuid4

from pydantic import BaseModel, Field


WorkflowStatus = Literal[
    "created",
    "running",
    "awaiting_approval",
    "completed",
    "rejected",
    "failed",
    "cancelled",
]


class WorkflowRecord(BaseModel):
    workflow_id: str = Field(
        default_factory=lambda: str(uuid4())
    )
    trace_id: str
    incident_id: str

    status: WorkflowStatus = "created"

    # Serialized plan, so we can reconstruct it after a restart.
    plan: dict[str, Any] = Field(default_factory=dict)

    current_step_index: int = 0
    pending_approval_id: str | None = None

    # Store the last completed result or error for recovery.
    last_result: dict[str, Any] | None = None
    last_error: str | None = None

    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )
    updated_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )

    # Used for optimistic concurrency control.
    version: int = 0