from aegis.agents.diagnosis import RuleBasedDiagnosisAgent
from aegis.agents.investigation import InvestigationAgent
from aegis.agents.models import (
    DiagnosisReport,
    EvidenceItem,
    InvestigationReport,
    RemediationPlan,
)
from aegis.agents.planning import PlanningAgent
from aegis.graph.multi_agent_workflow import MultiAgentWorkflow
from aegis.tools.registry import create_default_registry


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
            investigation_summary="Database connection issue",
        )


class FakeDiagnosisAgent:
    def diagnose(self, report):
        return DiagnosisReport(
            incident_id=report.incident_id,
            suspected_root_cause="Database connection pool exhaustion",
            supporting_evidence_ids=["logs-1"],
            confidence=0.85,
            status="probable",
        )


class InconclusiveDiagnosisAgent:
    def diagnose(self, report):
        return DiagnosisReport(
            incident_id=report.incident_id,
            suspected_root_cause="Unknown",
            confidence=0.2,
            status="inconclusive",
            additional_evidence_needed=["Database connection metrics"],
        )


class FakePlanningAgent:
    def create_plan(self, diagnosis, investigation):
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
    assert result["diagnosis"]["status"] == "probable"
    assert "remediation_plan" in result
    assert result["approval_required"] is True


def test_inconclusive_diagnosis_skips_planning():
    workflow = MultiAgentWorkflow(
        investigation_agent=FakeInvestigationAgent(),
        diagnosis_agent=InconclusiveDiagnosisAgent(),
        planning_agent=FakePlanningAgent(),
    )

    result = workflow.run("INC-4821")

    assert result["status"] == "needs_more_investigation"
    assert "remediation_plan" not in result


def test_end_to_end_with_real_agents_offline():
    workflow = MultiAgentWorkflow(
        investigation_agent=InvestigationAgent(create_default_registry()),
        diagnosis_agent=RuleBasedDiagnosisAgent(),
        planning_agent=PlanningAgent(),
    )

    result = workflow.run("INC-4821")

    assert result["status"] == "awaiting_approval"
    assert result["diagnosis"]["status"] == "probable"
    assert result["diagnosis"]["supporting_evidence_ids"]

    actions = result["remediation_plan"]["actions"]
    assert [a["tool_name"] for a in actions] == [
        "get_service_health",
        "rollback_deployment",
    ]
    assert actions[1]["arguments"] == {"service_name": "payment-service"}


def test_healthy_service_is_inconclusive_offline():
    workflow = MultiAgentWorkflow(
        investigation_agent=InvestigationAgent(create_default_registry()),
        diagnosis_agent=RuleBasedDiagnosisAgent(),
        planning_agent=PlanningAgent(),
    )

    result = workflow.run("INC-1001")

    assert result["status"] == "needs_more_investigation"
    assert result["investigation"]["service_name"] == "user-service"
