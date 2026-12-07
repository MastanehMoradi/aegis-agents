from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field

from aegis.tools.builtin import SERVICE_NAME_PATTERN, Severity


class IncidentCreateRequest(BaseModel):
    incident_id: str = Field(min_length=1, max_length=50, pattern=r"^[A-Za-z0-9_-]+$")
    service_name: str = Field(pattern=SERVICE_NAME_PATTERN)
    severity: Severity
    description: str = Field(min_length=1, max_length=5_000)


class IncidentResponse(BaseModel):
    incident_id: str
    service_name: str
    severity: Severity
    description: str
    status: str
    created_at: datetime


class ApprovalDecisionRequest(BaseModel):
    approved: bool
    comment: str | None = Field(default=None, max_length=1_000)


class HealthResponse(BaseModel):
    status: Literal["ok"]
    version: str
    offline: bool
    tools: int
    llm_profiles: int


class JobSummary(BaseModel):
    diagnosis: dict[str, Any] | None = None
    remediation_plan: dict[str, Any] | None = None
    action_results: list[dict[str, Any]] = Field(default_factory=list)
    retrieved_item_ids: list[str] = Field(default_factory=list)
    usage: dict[str, Any] = Field(default_factory=dict)
