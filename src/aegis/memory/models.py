
from pydantic import BaseModel, Field


class IncidentMemory(BaseModel):
    incident_id: str
    service_name: str
    symptoms: list[str] = Field(default_factory=list)
    evidence: list[str] = Field(default_factory=list)
    suspected_root_cause: str
    resolution: str
    outcome: str
