from datetime import datetime, timezone
from typing import Any, Literal
from pydantic import BaseModel, Field


class InvestigationJob(BaseModel):
    job_id: str
    incident_id: str

    workflow_version: str
    workflow_thread_id: str

    status: Literal[
        "pending",
        "running",
        "completed",
        "failed",
    ] = "pending"

    result: dict[str, Any] | None = None
    error: str | None = None

    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )

    completed_at: datetime | None = None