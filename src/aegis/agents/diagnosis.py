"""Diagnosis agent: structured root-cause analysis grounded in current evidence."""

from aegis.agents.base import untrusted_block
from aegis.agents.models import DiagnosisReport, InvestigationReport, Severity
from aegis.llm.errors import InvalidModelOutputError
from aegis.llm.router import ModelRouter
from aegis.llm.schemas import LLMCallContext, TaskType

POOL_EXHAUSTION_SIGNALS = ("connection pool exhausted", "connection timeout")


class LLMDiagnosisAgent:

    def __init__(self, router: ModelRouter, system_prompt: str):
        self.router = router
        self.system_prompt = system_prompt

    async def diagnose(
        self,
        investigation: InvestigationReport,
        retrieval_context: str,
        *,
        feedback: list[str],
        llm: LLMCallContext,
    ) -> DiagnosisReport:
        sections = [
            untrusted_block("current_investigation", investigation.model_dump_json(indent=2)),
            untrusted_block("retrieved_context", retrieval_context),
        ]
        if feedback:
            sections.append(
                "Your previous diagnosis was rejected by validation:\n"
                + "\n".join(f"- {error}" for error in feedback)
                + "\nFix these problems."
            )

        response = await self.router.generate(
            TaskType.DIAGNOSIS,
            [("system", self.system_prompt), ("human", "\n\n".join(sections))],
            response_schema=DiagnosisReport,
            context=llm,
        )

        if not isinstance(response.content, DiagnosisReport):
            raise InvalidModelOutputError("Diagnosis model returned no structured report")

        return response.content


class RuleBasedDiagnosisAgent:
    """Deterministic diagnosis used offline and as an evaluation baseline."""

    async def diagnose(
        self,
        investigation: InvestigationReport,
        retrieval_context: str,
        *,
        feedback: list[str],
        llm: LLMCallContext,
    ) -> DiagnosisReport:
        evidence = {item.evidence_id: item for item in investigation.evidence}
        severity = _severity_from_error_rate(evidence.get("metrics-1"))

        matching = [
            item
            for item in investigation.evidence
            if any(
                signal in (item.observed_value or "").lower()
                for signal in POOL_EXHAUSTION_SIGNALS
            )
        ]

        if matching:
            supporting = [*matching]
            if "metrics-1" in evidence:
                supporting.append(evidence["metrics-1"])

            return DiagnosisReport(
                incident_id=investigation.incident_id,
                category="database_connection_pool_exhaustion",
                suspected_root_cause="Database connection pool exhaustion",
                severity=severity,
                supporting_evidence=[
                    f"{item.description}: {item.observed_value}" for item in supporting
                ],
                supporting_evidence_ids=[item.evidence_id for item in supporting],
                confidence=0.85,
                status="probable",
            )

        return DiagnosisReport(
            incident_id=investigation.incident_id,
            category="insufficient_information",
            suspected_root_cause="Insufficient evidence to identify root cause",
            severity=severity,
            confidence=0.2,
            status="inconclusive",
            additional_evidence_needed=[
                "Dependency health metrics",
                "Recent deployment history",
            ],
        )


def _severity_from_error_rate(item) -> Severity:
    try:
        error_rate = float(item.observed_value) if item else 0.0
    except (TypeError, ValueError):
        return "medium"

    if error_rate >= 0.25:
        return "high"
    if error_rate >= 0.05:
        return "medium"
    return "low"


def validate_diagnosis(
    investigation: InvestigationReport,
    diagnosis: DiagnosisReport,
) -> list[str]:
    """Deterministic grounding checks; the LLM is never trusted to self-validate."""
    errors = []

    if diagnosis.incident_id != investigation.incident_id:
        errors.append(
            f"Diagnosis incident ID {diagnosis.incident_id!r} does not match "
            f"investigation {investigation.incident_id!r}"
        )

    valid_ids = {item.evidence_id for item in investigation.evidence}
    referenced = set(diagnosis.supporting_evidence_ids) | set(
        diagnosis.contradicting_evidence_ids
    )
    unknown = referenced - valid_ids
    if unknown:
        errors.append(f"Diagnosis references unknown evidence IDs: {sorted(unknown)}")

    if diagnosis.status != "inconclusive" and not diagnosis.supporting_evidence_ids:
        errors.append("A conclusive diagnosis must cite supporting evidence IDs")

    return errors
