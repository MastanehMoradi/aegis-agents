from typing import Literal

from pydantic import BaseModel, Field


class InvestigationStep(BaseModel):
    step_id: str
    objective: str
    status: Literal[
        "pending",
        "in_progress",
        "completed",
        "blocked",
    ] = "pending"
    result_summary: str | None = None


class InvestigationPlan(BaseModel):
    incident_id: str
    steps: list[InvestigationStep] = Field(
        min_length=1,
        max_length=10,
    )