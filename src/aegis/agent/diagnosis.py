from src.aegis.agents.models import (
    DiagnosisReport,
    InvestigationReport,
)


class DiagnosisAgent:

    def diagnose(
        self,
        report: InvestigationReport,
    ) -> DiagnosisReport:

        evidence_text = " ".join(
            item.description + " " +
            (item.observed_value or "")
            for item in report.evidence
        ).lower()

        if (
            "connection pool exhausted" in evidence_text
            or "connection timeout" in evidence_text
        ):
            return DiagnosisReport(
                incident_id=report.incident_id,
                suspected_root_cause=(
                    "Database connection pool exhaustion"
                ),
                supporting_evidence=[
                    item.description
                    for item in report.evidence
                    if item.source == "logs"
                ],
                contradicting_evidence=[],
                confidence=0.85,
                status="probable",
            )

        return DiagnosisReport(
            incident_id=report.incident_id,
            suspected_root_cause=(
                "Insufficient evidence to identify root cause"
            ),
            supporting_evidence=[],
            contradicting_evidence=[],
            confidence=0.2,
            status="inconclusive",
        )