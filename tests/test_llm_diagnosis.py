from aegis.agents.models import (
    EvidenceItem,
    InvestigationReport,
    DiagnosisReport,
)

from aegis.agents.llm_diagnosis import (
    LLMDiagnosisAgent,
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
        unknowns=[],
        investigation_summary="Payment service is degraded.",
    )


def test_diagnosis_with_valid_evidence():

    report = make_investigation_report()

    fake_response = DiagnosisReport(
        incident_id="INC-4821",
        suspected_root_cause="Database connection pool exhaustion",
        supporting_evidence=[
            "The logs indicate connection pool exhaustion."
        ],
        supporting_evidence_ids=[
            "metrics-1",
            "logs-1",
        ],
        confidence=0.85,
        status="probable",
    )

    fake_model = FakeStructuredModel(fake_response)

    agent = LLMDiagnosisAgent(
        structured_model=fake_model
    )

    result = agent.diagnose(report)

    assert result.status == "probable"
    assert result.incident_id == "INC-4821"
    assert "logs-1" in result.supporting_evidence_ids


def test_diagnosis_rejects_unknown_evidence():

    report = make_investigation_report()

    fake_response = DiagnosisReport(
        incident_id="INC-4821",
        suspected_root_cause="Database issue",
        supporting_evidence_ids=["invented-evidence"],
        confidence=0.9,
        status="probable",
    )

    agent = LLMDiagnosisAgent(
        structured_model=FakeStructuredModel(fake_response)
    )

    try:
        agent.diagnose(report)
        assert False, "Expected ValueError"
    except ValueError as exc:
        assert "unknown evidence IDs" in str(exc)


def test_diagnosis_rejects_wrong_incident():

    report = make_investigation_report()

    fake_response = DiagnosisReport(
        incident_id="INC-1001",
        suspected_root_cause="Database issue",
        confidence=0.9,
        status="probable",
    )

    agent = LLMDiagnosisAgent(
        structured_model=FakeStructuredModel(fake_response)
    )

    try:
        agent.diagnose(report)
        assert False, "Expected ValueError"
    except ValueError as exc:
        assert "incident ID" in str(exc)