from typing import Any, Literal, Protocol
from uuid import uuid4

from langgraph.graph import END, START, StateGraph

from aegis.agents.models import (
    DiagnosisReport,
    InvestigationReport,
    RemediationPlan,
)
from aegis.graph.state import MultiAgentState

APPROVAL_REQUIRED_RISKS = {"medium", "high"}


class Investigator(Protocol):
    def investigate(self, incident_id: str) -> InvestigationReport: ...


class Diagnoser(Protocol):
    def diagnose(self, report: InvestigationReport) -> DiagnosisReport: ...


class Planner(Protocol):
    def create_plan(
        self,
        diagnosis: DiagnosisReport,
        investigation: InvestigationReport,
    ) -> RemediationPlan: ...


class MultiAgentWorkflow:
    """Investigate -> diagnose -> (plan) -> finish.

    Planning is skipped when the diagnosis is inconclusive. The workflow
    only proposes remediation; nothing is executed.
    """

    def __init__(
        self,
        investigation_agent: Investigator,
        diagnosis_agent: Diagnoser,
        planning_agent: Planner,
    ) -> None:
        self.investigation_agent = investigation_agent
        self.diagnosis_agent = diagnosis_agent
        self.planning_agent = planning_agent

        builder = StateGraph(MultiAgentState)

        builder.add_node("investigate", self.investigate_node)
        builder.add_node("diagnose", self.diagnose_node)
        builder.add_node("plan", self.plan_node)
        builder.add_node("finish", self.finish_node)

        builder.add_edge(START, "investigate")
        builder.add_edge("investigate", "diagnose")
        builder.add_conditional_edges(
            "diagnose",
            self.route_after_diagnosis,
            {"plan": "plan", "finish": "finish"},
        )
        builder.add_edge("plan", "finish")
        builder.add_edge("finish", END)

        self.graph = builder.compile()

    def investigate_node(self, state: MultiAgentState) -> dict[str, Any]:
        report = self.investigation_agent.investigate(state["incident_id"])

        return {
            "investigation": report.model_dump(mode="json"),
            "current_agent": "investigation",
        }

    def diagnose_node(self, state: MultiAgentState) -> dict[str, Any]:
        investigation = InvestigationReport.model_validate(
            state["investigation"]
        )
        diagnosis = self.diagnosis_agent.diagnose(investigation)

        return {
            "diagnosis": diagnosis.model_dump(mode="json"),
            "current_agent": "diagnosis",
        }

    @staticmethod
    def route_after_diagnosis(
        state: MultiAgentState,
    ) -> Literal["plan", "finish"]:
        if state["diagnosis"]["status"] == "inconclusive":
            return "finish"

        return "plan"

    def plan_node(self, state: MultiAgentState) -> dict[str, Any]:
        diagnosis = DiagnosisReport.model_validate(state["diagnosis"])
        investigation = InvestigationReport.model_validate(
            state["investigation"]
        )
        plan = self.planning_agent.create_plan(diagnosis, investigation)

        return {
            "remediation_plan": plan.model_dump(mode="json"),
            "approval_required": plan.requires_human_approval
            or any(
                action.risk in APPROVAL_REQUIRED_RISKS
                for action in plan.actions
            ),
            "current_agent": "planning",
        }

    @staticmethod
    def finish_node(state: MultiAgentState) -> dict[str, Any]:
        if state["diagnosis"]["status"] == "inconclusive":
            status = "needs_more_investigation"
        elif state.get("approval_required"):
            status = "awaiting_approval"
        else:
            status = "completed"

        return {"status": status, "current_agent": "orchestrator"}

    def run(self, incident_id: str) -> MultiAgentState:
        return self.graph.invoke(
            {
                "incident_id": incident_id,
                "trace_id": str(uuid4()),
                "status": "started",
            },
            config={"recursion_limit": 15},
        )
