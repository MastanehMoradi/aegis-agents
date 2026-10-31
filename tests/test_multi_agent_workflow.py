from aegis.agents.models import (
    InvestigationReport,
    EvidenceItem,
    DiagnosisReport,
    RemediationPlan,
)

from aegis.graph.multi_agent_workflow import (
    MultiAgentWorkflow,
)


class FakeInvestigationAgent:

    def investigate(self, incident_id):

        return InvestigationReport(
            incident_id=incident_id,
            service_name="payment-service",
            evidence=[
                EvidenceItem(
                    evidence_id="logs-1",
                    source="logs",
                    description="Connection pool exhausted",
                    observed_value="connection pool exhausted",
                    confidence=1.0,
                )
            ],
            unknowns=[],
            investigation_summary="Database connection issue",
        )


class FakeDiagnosisAgent:

    def diagnose(self, report):

        return DiagnosisReport(
            incident_id=report.incident_id,
            suspected_root_cause=(
                "Database connection pool exhaustion"
            ),
            supporting_evidence_ids=["logs-1"],
            confidence=0.85,
            status="probable",
        )


class FakePlanningAgent:

    def create_plan(self, diagnosis):

        return RemediationPlan(
            incident_id=diagnosis.incident_id,
            diagnosis=diagnosis.suspected_root_cause,
            actions=[],
            requires_human_approval=True,
        )


def test_multi_agent_workflow():

    workflow = MultiAgentWorkflow(
        investigation_agent=FakeInvestigationAgent(),
        diagnosis_agent=FakeDiagnosisAgent(),
        planning_agent=FakePlanningAgent(),
    )

    result = workflow.run("INC-4821")

    assert result["status"] == "awaiting_approval"

    assert (
        result["diagnosis"]["status"] == "probable"
    )

    assert "remediation_plan" in result

    assert result["approval_required"] is True


def test_inconclusive_diagnosis_skips_planning():

    class InconclusiveDiagnosisAgent:

        def diagnose(self, report):

            return DiagnosisReport(
                incident_id=report.incident_id,
                suspected_root_cause="Unknown",
                confidence=0.2,
                status="inconclusive",
                additional_evidence_needed=[
                    "Database connection metrics"
                ],
            )

    workflow = MultiAgentWorkflow(
        investigation_agent=FakeInvestigationAgent(),
        diagnosis_agent=InconclusiveDiagnosisAgent(),
        planning_agent=FakePlanningAgent(),
    )

    result = workflow.run("INC-4821")

    assert result["status"] == "needs_more_investigation"

    assert "remediation_plan" not in result