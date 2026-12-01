from datetime import datetime, timezone

from pydantic import BaseModel, Field


class IncidentMemory(BaseModel):

    tenant_id: str
    incident_id: str
    service_name: str

    symptoms: list[str] = Field(default_factory=list)

    root_cause: str

    evidence: list[str] = Field(default_factory=list)

    remediation: list[str] = Field(default_factory=list)

    outcome: str

    resolved_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )