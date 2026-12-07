"""Typed reports exchanged by agents: Investigation -> Diagnosis -> Remediation plan."""

from typing import Any, Literal

from pydantic import BaseModel, Field

from aegis.security.policy import RiskLevel

Severity = Literal["low", "medium", "high", "critical"]


class EvidenceItem(BaseModel):
    evidence_id: str
    source: str
    description: str
    observed_value: str | None = None
    confidence: float = Field(ge=0, le=1)
    # Sanitisation flags from the secure tool executor (e.g. possible_prompt_injection).
    flags: list[str] = Field(default_factory=list)


class InvestigationReport(BaseModel):
    incident_id: str
    service_name: str
    reported_severity: Severity | None = None
    evidence: list[EvidenceItem] = Field(default_factory=list)
    unknowns: list[str] = Field(default_factory=list)
    investigation_summary: str


class DiagnosisReport(BaseModel):
    incident_id: str
    category: str = Field(
        description="snake_case failure category, e.g. database_connection_pool_exhaustion",
    )
    suspected_root_cause: str
    severity: Severity
    supporting_evidence: list[str] = Field(default_factory=list)
    # Machine-verifiable references to EvidenceItem.evidence_id.
    supporting_evidence_ids: list[str] = Field(default_factory=list)
    contradicting_evidence_ids: list[str] = Field(default_factory=list)
    confidence: float = Field(ge=0, le=1)
    status: Literal["confirmed", "probable", "inconclusive"]
    additional_evidence_needed: list[str] = Field(default_factory=list)


class ProposedAction(BaseModel):
    """An action suggested by the planning agent. Risk is never self-reported."""

    tool_name: str
    arguments: dict[str, Any] = Field(default_factory=dict)
    reason: str


class ProposedPlan(BaseModel):
    actions: list[ProposedAction] = Field(default_factory=list, max_length=5)
    rationale: str


class RemediationAction(ProposedAction):
    risk: RiskLevel
    requires_approval: bool


class RejectedAction(ProposedAction):
    rejection_reason: str


class RemediationPlan(BaseModel):
    incident_id: str
    diagnosis: str
    rationale: str = ""
    actions: list[RemediationAction] = Field(default_factory=list)
    rejected_actions: list[RejectedAction] = Field(default_factory=list)

    @property
    def requires_approval(self) -> bool:
        return any(action.requires_approval for action in self.actions)
