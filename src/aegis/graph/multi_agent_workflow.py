from uuid import uuid4

from aegis.graph.state import ParallelState
from langgraph.graph import StateGraph, START, END

from aegis.graph.multi_agent_state import MultiAgentState

from aegis.agents.models import (
    InvestigationReport,
    DiagnosisReport,
    RemediationPlan,
)


class MultiAgentWorkflow:

    def __init__(
        self,
        investigation_agent,
        diagnosis_agent,
        planning_agent,
    ):

        self.investigation_agent = investigation_agent
        self.diagnosis_agent = diagnosis_agent
        self.planning_agent = planning_agent



        builder = StateGraph(ParallelState)

        builder.add_node(
            "investigate_component",
            investigate_component,
        )

        builder.add_conditional_edges(
            START,
            dispatch_investigations,
            ["investigate_component"],
        )

        builder.add_edge(
            "investigate_component",
            END,
        )

        parallel_graph = builder.compile()


        # builder = StateGraph(MultiAgentState)

        # builder.add_node(
        #     "investigate",
        #     self.investigate_node,
        # )

        builder.add_node(
            "diagnose",
            self.diagnose_node,
        )

        builder.add_node(
            "plan",
            self.plan_node,
        )

        builder.add_node(
            "finish",
            self.finish_node,
        )

        builder.add_edge(START, "investigate")
        builder.add_edge("investigate", "diagnose")

        builder.add_conditional_edges(
            "diagnose",
            self.route_after_diagnosis,
            {
                "plan": "plan",
                "finish": "finish",
            },
        )

        builder.add_edge("plan", "finish")
        builder.add_edge("finish", END)

        self.graph = builder.compile()

    def investigate_node(self, state):

        report = self.investigation_agent.investigate(
            state["incident_id"]
        )

        return {
            "investigation": report.model_dump(),
            "current_agent": "investigation",
        }

    def diagnose_node(self, state):

        investigation = InvestigationReport.model_validate(
            state["investigation"]
        )

        diagnosis = self.diagnosis_agent.diagnose(
            investigation
        )

        return {
            "diagnosis": diagnosis.model_dump(),
            "current_agent": "diagnosis",
        }

    def plan_node(self, state):

        diagnosis = DiagnosisReport.model_validate(
            state["diagnosis"]
        )

        plan = self.planning_agent.create_plan(
            diagnosis
        )

        return {
            "remediation_plan": plan.model_dump(),
            "approval_required": plan.requires_human_approval,
            "current_agent": "planning",
        }

    def route_after_diagnosis(self, state):

        diagnosis = DiagnosisReport.model_validate(
            state["diagnosis"]
        )

        if diagnosis.status == "inconclusive":
            return "finish"

        return "plan"

    def finish_node(self, state):

        diagnosis = DiagnosisReport.model_validate(
            state["diagnosis"]
        )

        if diagnosis.status == "inconclusive":
            status = "needs_more_investigation"
        else:
            status = "awaiting_approval"

        return {
            "status": status,
            "current_agent": "orchestrator",
        }

    def run(self, incident_id: str):

        return self.graph.invoke(
            {
                "incident_id": incident_id,
                "trace_id": str(uuid4()),
                "status": "started",
            },
            config={
                "recursion_limit": 15,
            },
        )