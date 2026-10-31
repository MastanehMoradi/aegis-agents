from typing import Any, Callable

from aegis.graph import state
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import interrupt

from src.aegis.graph.state import AegisGraphState
from langgraph.types import RetryPolicy
from aegis.agents.models import (
    InvestigationReport,
)
from aegis.agents.llm_diagnosis import (
    LLMDiagnosisAgent,
)



#        START
#          |
#          v
#     Agent (LLM)
#          |
#          v
#   Does it request a tool?
#        /       \
#      Yes        No
#       |          |
#       v          v
#  Tool executor  END
#       |
#       v
#  Tool result
#       |
#       +---------> Agent (LLM)
#                     |
#                     v
#                 Decide again


class AegisGraph:

    def __init__(
        self,
        investigation_agent,
        planning_agent,
        execute_plan: Callable[[dict[str, Any]], dict[str, Any]],
        diagnosis_agent=None,
    ):
        self.investigation_agent = investigation_agent
        self.planning_agent = planning_agent
        self.execute_plan = execute_plan
        self.diagnosis_agent = (
            diagnosis_agent or LLMDiagnosisAgent()
        )

    def investigate_node(
        self,
        state: AegisGraphState,
    ) -> dict:

        report = self.investigation_agent.investigate(
            state["incident_id"]
        )

        return {
            "investigation": report.model_dump(mode="json"),
            "status": "investigated",
        }

    def diagnose_node(
        self,
        state: AegisGraphState,
    ) -> dict:

        investigation = InvestigationReport.model_validate(
            state["investigation"]
        )

        diagnosis = self.diagnosis_agent.diagnose(
            investigation
        )

        return {
            "diagnosis": diagnosis.model_dump(),
            "additional_evidence_needed": (
                diagnosis.additional_evidence_needed
            ),
        }

    @staticmethod
    def _investigation_model(data):
        from src.aegis.agents.models import InvestigationReport

        return InvestigationReport.model_validate(data)

    def planning_node(
        self,
        state: AegisGraphState,
    ) -> dict:

        from src.aegis.agents.models import DiagnosisReport

        diagnosis = DiagnosisReport.model_validate(
            state["diagnosis"]
        )

        plan = self.planning_agent.create_plan(diagnosis)

        return {
            "remediation_plan": plan.model_dump(mode="json"),
            "approval_required": (
                plan.requires_human_approval
                or any(
                    action.risk in {"medium", "high"}
                    for action in plan.actions
                )
            ),
            "status": "planned",
        }

    @staticmethod
    def route_after_planning(state: AegisGraphState) -> str:

        if not state.get("remediation_plan", {}).get("actions"):
            return "finish"

        if state.get("approval_required", True):
            return "approval"

        return "execute"

    @staticmethod
    def approval_node(state: AegisGraphState) -> dict:

        decision = interrupt({
            "type": "human_approval_required",
            "incident_id": state["incident_id"],
            "plan": state["remediation_plan"],
            "message": "Approve or reject this remediation plan.",
        })

        return {
            "approval_decision": decision,
            "status": "approval_received",
        }

    @staticmethod
    def route_after_approval(state: AegisGraphState) -> str:

        decision = state.get("approval_decision") or {}

        if decision.get("approved") is True:
            return "execute"

        return "finish"

    def execute_node(self, state: AegisGraphState) -> dict:

        result = self.execute_plan(
            state["remediation_plan"]
        )

        return {
            "execution_result": result,
            "status": "completed",
        }

    @staticmethod
    def finish_node(state: AegisGraphState) -> dict:

        if state.get("status") != "completed":
            return {
                "status": "finished_without_execution"
            }

        return {}


    def additional_investigation_node(
            self,
            state: AegisGraphState,
        ) -> dict:

            requested = state.get(
                "additional_evidence_needed",
                [],
            )

            new_report = self.investigation_agent.investigate_additional(
                incident_id=state["incident_id"],
                requested_evidence=requested,
            )

            previous = self._investigation_model(
                state["investigation"]
            )

            combined_report = previous.model_copy(
                update={
                    "evidence": previous.evidence + new_report.evidence,
                    "unknowns": new_report.unknowns,
                    "investigation_summary": (
                        previous.investigation_summary
                        + " "
                        + new_report.investigation_summary
                    ),
                }
            )

            attempt = state.get("investigation_attempts", 0) + 1

            return {
                "investigation": combined_report.model_dump(mode="json"),
                "investigation_attempts": attempt,
                "additional_evidence_needed": [],
                "investigation_history": [
                    {
                        "attempt": attempt,
                        "summary": new_report.investigation_summary,
                        "evidence_count": len(new_report.evidence),
                    }
                ],
                "status": "additional_investigation_completed",
            }
    

    def route_after_diagnosis(
        self,
        state: AegisGraphState,
    ) -> str:

        diagnosis = state["diagnosis"]

        if diagnosis["status"] != "inconclusive":
            return "plan"

        attempts = state.get("investigation_attempts", 0)
        maximum = state.get("max_investigation_attempts", 3)

        if attempts >= maximum:
            return "escalate"

        if not diagnosis.get("additional_evidence_needed"):
            return "escalate"

        return "investigate_more"


    def route_after_additional_investigation(
        self,
        state: AegisGraphState,
    ) -> str:

        if not state.get("investigation", {}).get("evidence"):
            return "escalate"

        return "diagnose"


    def escalate_node(
        self,
        state: AegisGraphState,
    ) -> dict:

        return {
            "status": "escalated",
            "error": (
                "Unable to establish a sufficiently supported diagnosis "
                "within the investigation limit."
            ),
        }


    
    def build(self):

        builder = StateGraph(AegisGraphState)

        builder.add_node(
            "investigate",
            self.investigate_node,
            retry_policy=RetryPolicy(
                initial_interval=1.0,
                backoff_factor=2.0,
                max_interval=10.0,
                max_attempts=3,
                jitter=True,
                retry_on=(TimeoutError, ConnectionError),
            ),
         )

        builder.add_node(
            "diagnose",
            self.diagnose_node,
        )

        builder.add_node(
            "plan",
            self.planning_node,
        )

        builder.add_node(
            "approval",
            self.approval_node,
        )

        builder.add_node(
            "execute",
            self.execute_node,
        )

        builder.add_node(
            "finish",
            self.finish_node,
        )

        builder.add_node(
            "investigate_more",
            self.additional_investigation_node,
        )

        builder.add_node(
            "escalate",
            self.escalate_node,
        )

        builder.add_edge(START, "investigate")
        builder.add_edge("investigate", "diagnose")
        builder.add_edge("diagnose", "plan")

        builder.add_conditional_edges(
            "diagnose",
            self.route_after_diagnosis,
            {
                "investigate_more": "investigate_more",
                "plan": "plan",
                "escalate": "escalate",
            },
        )

        builder.add_conditional_edges(
            "investigate_more",
            self.route_after_additional_investigation,
            {
                "diagnose": "diagnose",
                "escalate": "escalate",
            },
        )

        builder.add_edge("escalate", END)

        builder.add_conditional_edges(
            "plan",
            self.route_after_planning,
            {
                "approval": "approval",
                "execute": "execute",
                "finish": "finish",
            },
        )

        builder.add_conditional_edges(
            "approval",
            self.route_after_approval,
            {
                "execute": "execute",
                "finish": "finish",
            },
        )

        builder.add_edge("execute", "finish")
        builder.add_edge("finish", END)

# In memory checkpointer is used for storing the state of the graph execution.
# In production it should be replaced with a persistent checkpointer, such as a database or a distributed cache, to ensure the state of the graph execution is reliably stored.
# or sqllite or postgresql can be used as persistent checkpointers.
        return builder.compile(
            checkpointer=InMemorySaver()    
        )