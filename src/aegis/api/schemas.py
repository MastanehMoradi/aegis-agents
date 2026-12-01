from typing import Any, Literal

from pydantic import BaseModel, Field


class IncidentCreateRequest(BaseModel):
    incident_id: str
    service_name: str
    severity: Literal["low", "medium", "high", "critical"]
    description: str
    symptoms: list[str] = Field(default_factory=list)


class IncidentResponse(BaseModel):
    incident_id: str
    status: str
    message: str


class InvestigationResponse(BaseModel):
    incident_id: str
    status: str
    diagnosis: dict[str, Any] | None = None
    error: str | None = None