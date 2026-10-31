from typing import Literal

from pydantic import BaseModel, Field

# Our communication contract will look like this:
# InvestigationInput
#        |
#        v
# InvestigationReport
#        |
#        v
# DiagnosisReport
#        |
#        v
# RemediationPlan
#        |
#        v
# ExecutionOutcome




from pydantic import BaseModel, Field
from typing import Literal


class EvidenceItem(BaseModel):
    evidence_id: str
    source: str
    description: str
    observed_value: str | None = None
    confidence: float = Field(ge=0, le=1)


class InvestigationReport(BaseModel):
    incident_id: str
    service_name: str
    evidence: list[EvidenceItem] = Field(default_factory=list)
    unknowns: list[str] = Field(default_factory=list)
    investigation_summary: str


class DiagnosisReport(BaseModel):
    incident_id: str

    suspected_root_cause: str

    # Human-readable explanations
    supporting_evidence: list[str] = Field(default_factory=list)
    contradicting_evidence: list[str] = Field(default_factory=list)

    # Machine-verifiable references
    supporting_evidence_ids: list[str] = Field(default_factory=list)
    contradicting_evidence_ids: list[str] = Field(default_factory=list)

    confidence: float = Field(ge=0, le=1)

    status: Literal[
        "confirmed",
        "probable",
        "inconclusive"
    ]

    additional_evidence_needed: list[str] = Field(
        default_factory=list
    )


# class DiagnosisReport(BaseModel):
#     incident_id: str

#     suspected_root_cause: str

#     supporting_evidence: list[str] = Field(
#         default_factory=list
#     )

#     contradicting_evidence: list[str] = Field(
#         default_factory=list
#     )

#     confidence: float = Field(ge=0, le=1)

#     status: Literal[
#         "confirmed",
#         "probable",
#         "inconclusive",
#     ]

#     additional_evidence_needed: list[str] = Field(
#         default_factory=list
#     )


class RemediationAction(BaseModel):
    tool_name: str
    arguments: dict
    reason: str
    risk: Literal["low", "medium", "high"]


class RemediationPlan(BaseModel):
    incident_id: str
    diagnosis: str

    actions: list[RemediationAction] = Field(
        default_factory=list
    )

    requires_human_approval: bool = True