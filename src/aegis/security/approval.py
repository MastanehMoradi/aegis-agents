from datetime import datetime, timezone
from typing import Literal
from uuid import uuid4

from pydantic import BaseModel, Field


ApprovalStatus = Literal[
    "pending",
    "approved",
    "rejected",
    "expired",
    "executing",
    "executed",
    "failed",
]


class ApprovalRequest(BaseModel):
    approval_id: str = Field(
        default_factory=lambda: str(uuid4())
    )
    trace_id: str
    action: str
    arguments: dict
    reason: str
    evidence: list[str] = Field(default_factory=list)
    status: ApprovalStatus = "pending"
    requested_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )
    decided_by: str | None = None
    decided_at: datetime | None = None