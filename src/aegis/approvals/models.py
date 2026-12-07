from datetime import datetime, timezone
from typing import Any, Literal

from pydantic import BaseModel, Field

ApprovalStatus = Literal["PENDING", "APPROVED", "REJECTED", "EXPIRED"]


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class ApprovalAction(BaseModel):
    tool_name: str
    arguments: dict[str, Any] = Field(default_factory=dict)
    risk: str
    reason: str = ""


class ApprovalRequest(BaseModel):
    approval_id: str
    tenant_id: str
    incident_id: str
    thread_id: str
    actions: list[ApprovalAction]
    requested_by: str

    status: ApprovalStatus = "PENDING"
    reviewer_id: str | None = None
    comment: str | None = None

    requested_at: datetime = Field(default_factory=_utcnow)
    expires_at: datetime
    decided_at: datetime | None = None
