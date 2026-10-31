from aegis.agents.models import DiagnosisReport, InvestigationReport

POOL_EXHAUSTION_SIGNALS = ("connection pool exhausted", "connection timeout")


class RuleBasedDiagnosisAgent:
    """Deterministic diagnosis; useful offline and as a baseline for the LLM agent."""

    def diagnose(self, report: InvestigationReport) -> DiagnosisReport:
        matching = [
            item
            for item in report.evidence
            if any(
                signal in (item.observed_value or "").lower()
                for signal in POOL_EXHAUSTION_SIGNALS
            )
        ]

        if matching:
            return DiagnosisReport(
                incident_id=report.incident_id,
                suspected_root_cause="Database connection pool exhaustion",
                supporting_evidence=[
                    f"{item.description}: {item.observed_value}"
                    for item in matching
                ],
                supporting_evidence_ids=[
                    item.evidence_id for item in matching
                ],
                confidence=0.85,
                status="probable",
            )

        return DiagnosisReport(
            incident_id=report.incident_id,
            suspected_root_cause=(
                "Insufficient evidence to identify root cause"
            ),
            confidence=0.2,
            status="inconclusive",
            additional_evidence_needed=[
                "Database connection pool metrics",
                "Recent deployment history",
            ],
        )
