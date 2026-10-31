import pytest

from aegis.agents.llm_diagnosis import LLMDiagnosisAgent
from aegis.agents.models import (
    DiagnosisReport,
    EvidenceItem,
    InvestigationReport,
)


class FakeStructuredModel:
    def __init__(self, response):
        self.response = response

    def invoke(self, messages):
        return self.response


def make_investigation_report():
    return InvestigationReport(
        incident_id="INC-4821",
        service_name="payment-service",
        evidence=[
            EvidenceItem(
                evidence_id="metrics-1",
                source="metrics",
                description="High error rate",
                observed_value="0.37",
                confidence=1.0,
            ),
            EvidenceItem(
                evidence_id="logs-1",
                source="logs",
                description="Connection pool exhausted",
                observed_value="connection pool exhausted",
                confidence=1.0,
            ),
        ],
        investigation_summary="Payment service is degraded.",
    )


def make_agent(response):
    return LLMDiagnosisAgent(structured_model=FakeStructuredModel(response))


def test_diagnosis_with_valid_evidence():
    response = DiagnosisReport(
        incident_id="INC-4821",
        suspected_root_cause="Database connection pool exhaustion",
        supporting_evidence=["The logs indicate connection pool exhaustion."],
        supporting_evidence_ids=["metrics-1", "logs-1"],
        confidence=0.85,
        status="probable",
    )

    result = make_agent(response).diagnose(make_investigation_report())

    assert result.status == "probable"
    assert result.incident_id == "INC-4821"
    assert "logs-1" in result.supporting_evidence_ids


def test_diagnosis_rejects_unknown_evidence():
    response = DiagnosisReport(
        incident_id="INC-4821",
        suspected_root_cause="Database issue",
        supporting_evidence_ids=["invented-evidence"],
        confidence=0.9,
        status="probable",
    )

    with pytest.raises(ValueError, match="unknown evidence IDs"):
        make_agent(response).diagnose(make_investigation_report())


def test_diagnosis_rejects_wrong_incident():
    response = DiagnosisReport(
        incident_id="INC-1001",
        suspected_root_cause="Database issue",
        confidence=0.9,
        status="probable",
    )

    with pytest.raises(ValueError, match="incident ID"):
        make_agent(response).diagnose(make_investigation_report())
