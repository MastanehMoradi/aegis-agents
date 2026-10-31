from langgraph.types import Command

from src.aegis.graph.workflow import AegisGraph
from src.aegis.agents.models import (
    InvestigationReport,
    DiagnosisReport,
    RemediationPlan,
    RemediationAction,
)


class FakeInvestigationAgent:

    def investigate(self, incident_id):
        return InvestigationReport(
            incident_id=incident_id,
            service_name="payment-service",
            investigation_summary="Connection pool issue",
        )


class FakeDiagnosisAgent:

    def diagnose(self, report):
        return DiagnosisReport(
            incident_id=report.incident_id,
            suspected_root_cause="Database connection pool exhaustion",
            supporting_evidence=["Connection timeout"],
            confidence=0.9,
            status="probable",
        )


class FakePlanningAgent:

    def create_plan(self, diagnosis):
        return RemediationPlan(
            incident_id=diagnosis.incident_id,
            diagnosis=diagnosis.suspected_root_cause,
            actions=[
                RemediationAction(
                    tool_name="rollback_deployment",
                    arguments={
                        "service_name": "payment-service"
                    },
                    reason="Restore previous configuration",
                    risk="high",
                )
            ],
            requires_human_approval=True,
        )


def test_graph_pauses_and_resumes_after_approval():

    executed = []

    def fake_execute_plan(plan):
        executed.append(plan)
        return {"status": "completed"}

    graph = AegisGraph(
        investigation_agent=FakeInvestigationAgent(),
        diagnosis_agent=FakeDiagnosisAgent(),
        planning_agent=FakePlanningAgent(),
        execute_plan=fake_execute_plan,
    ).build()

    config = {
        "configurable": {
            "thread_id": "test-INC-4821",
        }
    }

    paused_result = graph.invoke(
        {"incident_id": "INC-4821"},
        config=config,
    )

    assert len(executed) == 0

    # The graph is interrupted and waiting for approval.
    assert paused_result["status"] == "planned"

    final_result = graph.invoke(
        Command(
            resume={"approved": True}
        ),
        config=config,
    )

    assert len(executed) == 1
    assert final_result["status"] == "completed"


def test_rejected_plan_is_not_executed():

    executed = []

    def fake_execute_plan(plan):
        executed.append(plan)
        return {"status": "completed"}

    graph = AegisGraph(
        investigation_agent=FakeInvestigationAgent(),
        diagnosis_agent=FakeDiagnosisAgent(),
        planning_agent=FakePlanningAgent(),
        execute_plan=fake_execute_plan,
    ).build()

    config = {
        "configurable": {
            "thread_id": "test-rejected-INC-4821",
        }
    }

    graph.invoke(
        {"incident_id": "INC-4821"},
        config=config,
    )

    result = graph.invoke(
        Command(
            resume={"approved": False}
        ),
        config=config,
    )

    assert executed == []
    assert result["status"] == "finished_without_execution"