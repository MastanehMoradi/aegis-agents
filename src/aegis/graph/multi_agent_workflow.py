from typing import Any, Literal, Protocol
from uuid import uuid4

from langgraph.graph import END, START, StateGraph
from aegis.graph.memory_nodes import MemoryNodes
from aegis.agents.models import InvestigationReport
from aegis.memory.models import IncidentMemory

from aegis.agents.models import (
    DiagnosisReport,
    InvestigationReport,
    RemediationPlan,
)
from aegis.graph.state import MultiAgentState
from langgraph.checkpoint.sqlite import SqliteSaver

from aegis.graph.multi_agent_state import MultiAgentState

from aegis.retrieval import context_builder
from aegis.retrieval.models import (
    RetrievalPlan,
    RetrievedItem
)


# Your graph now looks like this:
# START

# Workflow begins

# investigate

# Collect current incident evidence

# retrieve_memory

# Load historical context

# plan_retrieval

# Generate retrieval queries

# execute_retrieval

# Search runbooks and incident memory

# evaluate_retrieval

# Evaluate retrieval quality

# Conditional: retrieval sufficient?

# Retry → plan_retrieval · Otherwise → diagnose

# diagnose

# Generate structured root-cause analysis

# validate_diagnosis

# Check evidence IDs and incident identity

# judge_diagnosis

# Evaluate grounding and reasoning

# Conditional: diagnosis accepted?

# Accept → plan · Revise → diagnose · Reject → finish

# plan → finish → END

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
        investigation_agent,
        diagnosis_agent,
        planning_agent,
        observability_tracker,
        memory_nodes,
        retrieval_planner,
        retrieval_executor,
        retrieval_evaluator
    ):
        self.investigation_agent = investigation_agent
        self.diagnosis_agent = diagnosis_agent
        self.planning_agent = planning_agent
        self.observability_tracker = observability_tracker

        self.memory_nodes = memory_nodes
        self.retrieval_planner = retrieval_planner
        self.retrieval_executor = retrieval_executor
        self.retrieval_evaluator = retrieval_evaluator

        builder = StateGraph(MultiAgentState)

        builder.add_node("investigate", self.investigate_node)
        builder.add_node("retrieve_memory", self.memory_nodes.retrieve_memory_node)

        builder.add_node("plan_retrieval", self.plan_retrieval_node)
        builder.add_node("execute_retrieval", self.execute_retrieval_node)
        builder.add_node("evaluate_retrieval", self.evaluate_retrieval_node)

        builder.add_node("diagnose", self.diagnose_node)
        builder.add_node("validate_diagnosis", self.validate_diagnosis_node,)
        builder.add_node("judge_diagnosis", self.judge_diagnosis_node, )

        builder.add_node("plan", self.plan_node)
        builder.add_node("finish", self.finish_node)


        builder.add_edge(START, "investigate")

        builder.add_edge("investigate", "retrieve_memory")

        builder.add_edge("retrieve_memory", "plan_retrieval")

        builder.add_edge("plan_retrieval", "execute_retrieval")

        builder.add_edge("execute_retrieval", "evaluate_retrieval")

        # Evaluate retrieval quality
        builder.add_conditional_edges(
            "evaluate_retrieval",
            self.route_after_retrieval,
            {
                "retry": "plan_retrieval",
                "diagnose": "diagnose",
            },
        )

        # Validate diagnosis
        builder.add_edge("diagnose", "validate_diagnosis")

        builder.add_conditional_edges(
            "validate_diagnosis",
            self.route_after_validation,
            {
                "invalid": "finish",
                "judge": "judge_diagnosis",
            },
        )

        # Evaluate diagnosis quality
        builder.add_conditional_edges(
            "judge_diagnosis",
            self.route_after_judge,
            {
                "plan": "plan",
                "revise": "diagnose",
                "finish": "finish",
            },
        )

        # Complete remediation planning
        builder.add_edge("plan", "finish")

        # End workflow
        builder.add_edge("finish", END)
       
        self.checkpoint_context = SqliteSaver.from_conn_string(
            "aegis_checkpoints.db"
        )

        self.checkpointer = self.checkpoint_context.__enter__()

        self.graph = builder.compile(
            checkpointer=self.checkpointer
        )


    def retrieve_memory_node(self, state: MultiAgentState) -> dict[str, Any]:

        memories = memory_store.search_by_symptoms(
            service_name=state["service_name"],
            symptoms=state.get("symptoms", []),
            limit=5,
        )

        return {
            "historical_memories": [
                item["memory"].model_dump(mode="json")
                for item in memories
            ]
        }

    def investigate_node(self, state: MultiAgentState) -> dict[str, Any]:
         with self.observability_tracker.trace_operation(
        trace_id=state["trace_id"],
        operation="investigation",
        agent_name="investigationAgent",
    ) as span:
            report = self.investigation_agent.investigate(state["incident_id"])

            return {
                "investigation": report.model_dump(mode="json"),
                "current_agent": "investigation",
            }

    def diagnose_node(self, state: MultiAgentState):

        with self.observability_tracker.trace_operation(
        trace_id=state["trace_id"],
        operation="diagnose",
        agent_name="DiagnosisAgent",
    ) as span:
            # 1. Load current investigation
            investigation = InvestigationReport.model_validate(
                state["investigation"]
            )

            # 2. Load historical incident memories
            historical_memories = [
                IncidentMemory.model_validate(memory)
                for memory in state.get("historical_memories", [])
            ]

            # 3. Extract retrieved runbooks
            retrieved_items = state.get("retrieved_items", [])

            retrieved_runbooks = [
                item
                for item in retrieved_items
                if item.get("source_type") == "runbook"
            ]

            # # 4. Call diagnosis agent with all available context
            # diagnosis = self.diagnosis_agent.diagnose_with_context(
            #     investigation=investigation,
            #     historical_memories=historical_memories,
            #     retrieved_runbooks=retrieved_runbooks
            # )

            
            # retrieval_context = context_builder.build(
            #     state.get("retrieved_items", [])
            # )

            evaluation = state["retrieval_evaluation"]

            accepted_ids = set(evaluation["relevant_item_ids"])

            accepted_items = [
                item
                for item in state.get("retrieved_items", [])
                if item.get("item_id") in accepted_ids
            ]

            retrieval_context = self.context_builder.build(
                accepted_items
            )

            diagnosis = self.diagnosis_agent.diagnose(
                investigation=investigation,
                retrieval_context=retrieval_context,
            )

            # 5. Save diagnosis in workflow state
            return {
                "diagnosis": diagnosis.model_dump(mode="json"),
                "current_agent": "diagnosis"
            }


    def route_after_retrieval(
        self,
        state: MultiAgentState,
    ) -> str:

        evaluation = state["retrieval_evaluation"]

        if evaluation["decision"] == "retry":
            return "retry"

        return "diagnose"

    def judge_diagnosis_node(
        self,
        state: MultiAgentState,
    ) -> dict:
        with self.observability_tracker.trace_operation(
        trace_id=state["trace_id"],
        operation="diagnosis_evaluation",
        agent_name="diagnosisEvaluationAgent",
    ) as span:
            evaluation = self.diagnosis_judge.evaluate(
                investigation=state["investigation"],
                retrieval_context=state.get(
                    "retrieval_context",
                    "No retrieval context available.",
                ),
                diagnosis=state["diagnosis"],
            )

        return {
            "diagnosis_evaluation": evaluation.model_dump(mode="json")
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
    
    @staticmethod
    def route_after_retrieval(state):
        evaluation = state.get(
            "retrieval_evaluation",
            {}
        )

        round_number = state.get("retrieval_round", 0)

        if evaluation.get("sufficient"):
            return "diagnose"

        if round_number >= 2:
            return "diagnose"

        return "plan_retrieval"

    def execute_retrieval_node(state: MultiAgentState):

        with self.observability_tracker.trace_operation(
        trace_id=state["trace_id"],
        operation="retrieval_plan",
        agent_name="RetrievalAgent",
    ) as span:
            plan = RetrievalPlan.model_validate(
                state["retrieval_plan"]
            )

            results = retrieval_executor.execute(
                plan=plan,
                current_service=state["investigation"]["service_name"]
            )

            return {
                "retrieved_items": [
                    item.model_dump(mode="json")
                    if hasattr(item, "model_dump")
                    else item
                    for item in results
                ]
            }

    def plan_retrieval_node(
        self,
        state: MultiAgentState
    ) -> dict:

        incident_id = state["incident_id"]
        investigation = state["investigation"]

        # Ask LLM to determine what knowledge is needed
        plan = self.retrieval_planner.create_plan(
            incident={
                "incident_id": state["incident_id"],
                "service_name": state["investigation"]["service_name"]
            },
            investigation=state["investigation"]
        )

        return {
            "retrieval_plan": plan.model_dump(mode="json"),
            "current_agent": "retrieval_planner"
        }

        
    def evaluate_retrieval_node(
        self,
        state: MultiAgentState
    ) -> dict:

        retrieved_items = state.get("retrieved_items", [])

        # Convert dictionaries to RetrievedItem models
        items = [
            RetrievedItem.model_validate(item)
            for item in retrieved_items
        ]

        evaluation = self.retrieval_evaluator.evaluate(items)

        current_round = state.get("retrieval_round", 0)

        return {
            "retrieval_evaluation": evaluation,
            "retrieval_round": current_round,
            "current_agent": "retrieval_evaluator"
        }


    def evaluate_retrieval_node(
        self,
        state: MultiAgentState,
    ) -> dict:

        evaluation = self.retrieval_evaluator.evaluate(
            retrieved_items=state.get("retrieved_items", []),
            current_service=state["investigation"]["service_name"],
            retrieval_round=state.get("retrieval_round", 0),
        )

        return {
            "retrieval_evaluation": evaluation.model_dump(mode="json")
        }


    def validate_diagnosis_node(
        self,
        state: MultiAgentState,
    ) -> dict:

        errors = self.diagnosis_validator.validate(
            investigation=state["investigation"],
            diagnosis=state["diagnosis"],
        )

        return {
            "diagnosis_validation_errors": errors
        }
    

    def route_after_validation(
        self,
        state: MultiAgentState,
    ) -> str:

        if state.get("diagnosis_validation_errors"):
            return "invalid"

        return "judge"


    def route_after_judge(
        self,
        state: MultiAgentState,
    ) -> str:

        evaluation = state["diagnosis_evaluation"]
        decision = evaluation["decision"]

        if decision == "accept":
            return "plan"

        if decision == "revise":
            if state.get("diagnosis_revision_count", 0) < 1:
                return "revise"

        return "finish"