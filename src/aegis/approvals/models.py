from datetime import datetime, timezone
from typing import Literal
from pydantic import BaseModel, Field


class ApprovalRequest(BaseModel):
    approval_id: str
    incident_id: str
    tenant_id: str

    action: str
    action_parameters: dict

    status: Literal[
        "PENDING",
        "APPROVED",
        "REJECTED",
        "EXECUTING",
        "SUCCEEDED",
        "FAILED",
        "EXPIRED",
    ] = "PENDING"

    requested_by: str
    approved_by: str | None = None

    requested_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )

    decided_at: datetime | None = None