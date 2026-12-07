"""LangGraph workflow orchestrating the Aegis agents.

investigate -> plan_retrieval -> retrieve -> [retry: plan_retrieval]
            -> diagnose -> validate_diagnosis -> [revise: diagnose]
            -> plan_remediation -> request_approval -> await_approval (interrupt)
            -> execute_actions -> finish
"""

import functools
import logging
import time
import uuid
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from typing import Any

from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.errors import GraphInterrupt
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, interrupt

from aegis.agents.base import DiagnosisAgent, PlanningAgent, RetrievalAgent
from aegis.agents.diagnosis import validate_diagnosis
from aegis.agents.investigation import InvestigationAgent
from aegis.agents.models import (
    DiagnosisReport,
    InvestigationReport,
    RejectedAction,
    RemediationAction,
    RemediationPlan,
)
from aegis.approvals.models import ApprovalAction
from aegis.approvals.service import ApprovalService
from aegis.llm.schemas import LLMCallContext
from aegis.observability.telemetry import Telemetry
from aegis.reliability.budgets import TokenBudget
from aegis.retrieval.context import build_retrieval_context
from aegis.retrieval.evaluator import RetrievalEvaluator
from aegis.retrieval.models import (
    RetrievalEvaluation,
    RetrievalFilters,
    RetrievalPlan,
    RetrievedItem,
)
from aegis.retrieval.system import RetrievalSystem
from aegis.security.content import redact_secrets
from aegis.security.context import ExecutionContext
from aegis.tools.definition import ToolValidationError
from aegis.tools.executor import SecureToolExecutor, ToolDeniedError, ToolExecutionError
from aegis.workflow.state import WorkflowState

logger = logging.getLogger(__name__)

NodeFn = Callable[[WorkflowState], Awaitable[dict[str, Any]]]


@dataclass
class WorkflowLimits:
    max_retrieval_retries: int = 1
    max_diagnosis_attempts: int = 2
    max_tokens_per_run: int = 50_000
    max_cost_per_run_usd: float | None = 0.50
    recursion_limit: int = 50


@dataclass
class WorkflowResult:
    thread_id: str
    status: str
    state: dict[str, Any] = field(default_factory=dict)
    approval_id: str | None = None
    error: str | None = None


class IncidentWorkflow:

    def __init__(
        self,
        *,
        investigation_agent: InvestigationAgent,
        retrieval_agent: RetrievalAgent,
        diagnosis_agent: DiagnosisAgent,
        planning_agent: PlanningAgent,
        retrieval_system: RetrievalSystem,
        tool_executor: SecureToolExecutor,
        approvals: ApprovalService,
        telemetry: Telemetry,
        retrieval_evaluator: RetrievalEvaluator | None = None,
        limits: WorkflowLimits | None = None,
        checkpointer: BaseCheckpointSaver | None = None,
    ):
        self.investigation_agent = investigation_agent
        self.retrieval_agent = retrieval_agent
        self.diagnosis_agent = diagnosis_agent
        self.planning_agent = planning_agent
        self.retrieval_system = retrieval_system
        self.tool_executor = tool_executor
        self.approvals = approvals
        self.telemetry = telemetry
        self.limits = limits or WorkflowLimits()
        self.retrieval_evaluator = retrieval_evaluator or RetrievalEvaluator(
            max_retries=self.limits.max_retrieval_retries
        )
        # Interrupts for human approval require a checkpointer.
        self.graph = self._build_graph().compile(
            checkpointer=checkpointer or InMemorySaver()
        )

    # ------------------------------------------------------------------ public API

    async def start(
        self,
        incident_id: str,
        context: ExecutionContext,
        *,
        thread_id: str | None = None,
    ) -> WorkflowResult:
        thread_id = thread_id or f"{context.tenant_id}:{incident_id}:{uuid.uuid4().hex[:8]}"
        trace_id = context.trace_id or uuid.uuid4().hex
        context = context.model_copy(update={"incident_id": incident_id, "trace_id": trace_id})

        initial: WorkflowState = {
            "incident_id": incident_id,
            "trace_id": trace_id,
            "thread_id": thread_id,
            "context": context.model_dump(mode="json"),
            "status": "running",
            "usage": {"tokens": 0, "cost_usd": 0.0},
        }
        return await self._run(initial, thread_id)

    async def resume(self, thread_id: str) -> WorkflowResult:
        """Continue after an approval decision was recorded in the ApprovalService."""
        return await self._run(Command(resume={"thread_id": thread_id}), thread_id)

    async def get(self, thread_id: str) -> WorkflowResult | None:
        snapshot = await self.graph.aget_state(self._config(thread_id))
        if not snapshot.values:
            return None
        return self._result(thread_id, snapshot)

    # ------------------------------------------------------------------ graph

    def _build_graph(self) -> StateGraph:
        builder = StateGraph(WorkflowState)

        nodes: dict[str, NodeFn] = {
            "investigate": self._investigate,
            "plan_retrieval": self._plan_retrieval,
            "retrieve": self._retrieve,
            "diagnose": self._diagnose,
            "validate_diagnosis": self._validate_diagnosis,
            "plan_remediation": self._plan_remediation,
            "request_approval": self._request_approval,
            "await_approval": self._await_approval,
            "execute_actions": self._execute_actions,
            "finish": self._finish,
        }
        for name, node in nodes.items():
            builder.add_node(name, self._traced(name, node))

        builder.add_edge(START, "investigate")
        builder.add_edge("investigate", "plan_retrieval")
        builder.add_edge("plan_retrieval", "retrieve")
        builder.add_conditional_edges(
            "retrieve",
            self._route_after_retrieval,
            {"retry": "plan_retrieval", "diagnose": "diagnose"},
        )
        builder.add_edge("diagnose", "validate_diagnosis")
        builder.add_conditional_edges(
            "validate_diagnosis",
            self._route_after_validation,
            {"revise": "diagnose", "plan": "plan_remediation", "finish": "finish"},
        )
        builder.add_conditional_edges(
            "plan_remediation",
            self._route_after_planning,
            {
                "approval": "request_approval",
                "execute": "execute_actions",
                "finish": "finish",
            },
        )
        builder.add_edge("request_approval", "await_approval")
        builder.add_conditional_edges(
            "await_approval",
            self._route_after_approval,
            {
                "pending": "await_approval",
                "approved": "execute_actions",
                "rejected": "finish",
            },
        )
        builder.add_edge("execute_actions", "finish")
        builder.add_edge("finish", END)

        return builder

    def _traced(self, name: str, node: NodeFn) -> NodeFn:
        @functools.wraps(node)
        async def wrapper(state: WorkflowState) -> dict[str, Any]:
            started = time.perf_counter()
            status = "success"
            try:
                with self.telemetry.span(
                    f"workflow.{name}",
                    incident_id=state.get("incident_id"),
                    trace_id=state.get("trace_id"),
                ):
                    return await node(state)
            except GraphInterrupt:
                # How LangGraph pauses for human approval; not a failure.
                status = "interrupted"
                raise
            except Exception:
                status = "error"
                raise
            finally:
                self.telemetry.record_node(name, time.perf_counter() - started, status)

        return wrapper

    # ------------------------------------------------------------------ nodes

    async def _investigate(self, state: WorkflowState) -> dict[str, Any]:
        report, calls = await self.investigation_agent.investigate(
            state["incident_id"], self._context(state)
        )
        return {
            "investigation": report.model_dump(mode="json"),
            "tool_calls": [{**call.to_dict(), "phase": "investigation"} for call in calls],
            "retrieval_round": 0,
            "diagnosis_attempts": 0,
        }

    async def _plan_retrieval(self, state: WorkflowState) -> dict[str, Any]:
        previous = state.get("retrieval_evaluation")
        budget = self._budget(state)

        plan = await self.retrieval_agent.plan(
            self._investigation(state),
            previous=RetrievalEvaluation.model_validate(previous) if previous else None,
            llm=self._llm(state, budget),
        )
        return {"retrieval_plan": plan.model_dump(mode="json"), "usage": _usage(budget)}

    async def _retrieve(self, state: WorkflowState) -> dict[str, Any]:
        investigation = self._investigation(state)
        context = self._context(state)
        filters = RetrievalFilters(
            tenant_id=context.tenant_id,
            service_name=investigation.service_name,
        )

        results = self.retrieval_system.retrieve(
            RetrievalPlan.model_validate(state["retrieval_plan"]),
            filters,
        )

        # Keep earlier rounds' results; later rounds refine rather than replace.
        merged = {item["item_id"]: RetrievedItem.model_validate(item) for item in state.get("retrieved_items", [])}
        merged.update({item.item_id: item for item in results})
        items = sorted(merged.values(), key=lambda item: item.relevance_score, reverse=True)

        round_number = state.get("retrieval_round", 0)
        evaluation = self.retrieval_evaluator.evaluate(
            items, investigation.service_name, round_number
        )
        accepted = [item for item in items if item.item_id in set(evaluation.relevant_item_ids)]

        return {
            "retrieved_items": [item.model_dump(mode="json") for item in items],
            "retrieval_evaluation": evaluation.model_dump(mode="json"),
            "retrieval_context": build_retrieval_context(accepted),
            "retrieval_round": round_number + 1,
        }

    async def _diagnose(self, state: WorkflowState) -> dict[str, Any]:
        budget = self._budget(state)
        diagnosis = await self.diagnosis_agent.diagnose(
            self._investigation(state),
            state.get("retrieval_context", ""),
            feedback=state.get("diagnosis_errors", []),
            llm=self._llm(state, budget),
        )
        return {
            "diagnosis": diagnosis.model_dump(mode="json"),
            "diagnosis_attempts": state.get("diagnosis_attempts", 0) + 1,
            "usage": _usage(budget),
        }

    async def _validate_diagnosis(self, state: WorkflowState) -> dict[str, Any]:
        errors = validate_diagnosis(
            self._investigation(state),
            DiagnosisReport.model_validate(state["diagnosis"]),
        )
        return {"diagnosis_errors": errors}

    async def _plan_remediation(self, state: WorkflowState) -> dict[str, Any]:
        budget = self._budget(state)
        diagnosis = DiagnosisReport.model_validate(state["diagnosis"])
        context = self._context(state)

        proposal = await self.planning_agent.plan(
            diagnosis,
            self._investigation(state),
            state.get("retrieval_context", ""),
            llm=self._llm(state, budget),
        )

        # Risk and approval requirements come from the security policy, never the LLM.
        actions, rejected = [], []
        for proposed in proposal.actions:
            decision = self.tool_executor.policy.evaluate(proposed.tool_name, context.roles)
            registered = self.tool_executor.registry.has(proposed.tool_name)

            if decision.allowed and registered:
                actions.append(
                    RemediationAction(
                        **proposed.model_dump(),
                        risk=decision.risk,
                        requires_approval=decision.requires_approval,
                    )
                )
            else:
                rejected.append(
                    RejectedAction(
                        **proposed.model_dump(),
                        rejection_reason=decision.reason if registered else "Tool is not registered",
                    )
                )

        plan = RemediationPlan(
            incident_id=diagnosis.incident_id,
            diagnosis=diagnosis.suspected_root_cause,
            rationale=proposal.rationale,
            actions=actions,
            rejected_actions=rejected,
        )
        return {"remediation_plan": plan.model_dump(mode="json"), "usage": _usage(budget)}

    async def _request_approval(self, state: WorkflowState) -> dict[str, Any]:
        # Separate from await_approval so the request is created exactly once:
        # LangGraph re-runs an interrupted node from the start when resumed.
        plan = RemediationPlan.model_validate(state["remediation_plan"])
        context = self._context(state)

        request = self.approvals.create(
            tenant_id=context.tenant_id,
            incident_id=state["incident_id"],
            thread_id=state["thread_id"],
            requested_by=context.user_id,
            actions=[
                ApprovalAction(
                    tool_name=action.tool_name,
                    arguments=action.arguments,
                    risk=action.risk,
                    reason=action.reason,
                )
                for action in plan.actions
                if action.requires_approval
            ],
        )
        return {"approval": {"approval_id": request.approval_id, "status": request.status}}

    async def _await_approval(self, state: WorkflowState) -> dict[str, Any]:
        approval_id = state["approval"]["approval_id"]

        interrupt(
            {
                "approval_id": approval_id,
                "incident_id": state["incident_id"],
                "reason": "Human approval required for high-risk actions",
            }
        )

        # The resume payload is ignored: the ApprovalService is the source of truth.
        request = self.approvals.get(approval_id, self._context(state).tenant_id)
        return {"approval": {"approval_id": approval_id, "status": request.status}}

    async def _execute_actions(self, state: WorkflowState) -> dict[str, Any]:
        plan = RemediationPlan.model_validate(state["remediation_plan"])
        approval_id = state.get("approval", {}).get("approval_id")
        context = self._context(state).model_copy(update={"approval_id": approval_id})

        results = []
        for action in plan.actions:
            try:
                result = await self.tool_executor.execute(
                    action.tool_name, action.arguments, context
                )
                results.append(
                    {"tool_name": action.tool_name, "status": "success", "output": result.output}
                )
            except ToolDeniedError as exc:
                results.append({"tool_name": action.tool_name, "status": "denied", "error": str(exc)})
            except (ToolExecutionError, ToolValidationError) as exc:
                results.append({"tool_name": action.tool_name, "status": "failed", "error": str(exc)})

        return {
            "action_results": results,
            "tool_calls": [
                {"tool_name": item["tool_name"], "status": item["status"], "phase": "remediation"}
                for item in results
            ],
        }

    async def _finish(self, state: WorkflowState) -> dict[str, Any]:
        diagnosis = state.get("diagnosis", {})
        approval_status = state.get("approval", {}).get("status")
        error = None

        if state.get("diagnosis_errors"):
            status = "failed"
            error = "Diagnosis failed validation: " + "; ".join(state["diagnosis_errors"])
        elif diagnosis.get("status") == "inconclusive":
            status = "needs_more_investigation"
        elif approval_status in {"REJECTED", "EXPIRED"}:
            status = "rejected"
        elif any(item["status"] != "success" for item in state.get("action_results", [])):
            status = "completed_with_errors"
        else:
            status = "completed"

        return {"status": status, "error": error}

    # ------------------------------------------------------------------ routing

    @staticmethod
    def _route_after_retrieval(state: WorkflowState) -> str:
        return "retry" if state["retrieval_evaluation"]["decision"] == "retry" else "diagnose"

    def _route_after_validation(self, state: WorkflowState) -> str:
        if state.get("diagnosis_errors"):
            if state.get("diagnosis_attempts", 0) < self.limits.max_diagnosis_attempts:
                return "revise"
            return "finish"

        if state["diagnosis"]["status"] == "inconclusive":
            return "finish"

        return "plan"

    @staticmethod
    def _route_after_planning(state: WorkflowState) -> str:
        actions = state["remediation_plan"]["actions"]
        if not actions:
            return "finish"
        if any(action["requires_approval"] for action in actions):
            return "approval"
        return "execute"

    @staticmethod
    def _route_after_approval(state: WorkflowState) -> str:
        status = state["approval"]["status"]
        if status == "PENDING":
            return "pending"
        return "approved" if status == "APPROVED" else "rejected"

    # ------------------------------------------------------------------ helpers

    async def _run(self, graph_input: Any, thread_id: str) -> WorkflowResult:
        config = self._config(thread_id)
        started = time.perf_counter()

        try:
            await self.graph.ainvoke(graph_input, config=config)
        except Exception as exc:
            logger.exception("workflow_failed", extra={"thread_id": thread_id})
            self.telemetry.record_workflow("failed", time.perf_counter() - started)
            snapshot = await self.graph.aget_state(config)
            return WorkflowResult(
                thread_id=thread_id,
                status="failed",
                state=dict(snapshot.values),
                error=redact_secrets(f"{type(exc).__name__}: {exc}"),
            )

        snapshot = await self.graph.aget_state(config)
        result = self._result(thread_id, snapshot)

        if result.status != "awaiting_approval":
            self.telemetry.record_workflow(result.status, time.perf_counter() - started)

        return result

    def _result(self, thread_id: str, snapshot) -> WorkflowResult:
        values = dict(snapshot.values)
        approval_id = values.get("approval", {}).get("approval_id")

        if snapshot.next:
            status = "awaiting_approval" if "await_approval" in snapshot.next else "running"
        else:
            status = values.get("status", "running")

        return WorkflowResult(
            thread_id=thread_id,
            status=status,
            state=values,
            approval_id=approval_id,
            error=values.get("error"),
        )

    def _config(self, thread_id: str) -> dict[str, Any]:
        return {
            "configurable": {"thread_id": thread_id},
            "recursion_limit": self.limits.recursion_limit,
        }

    @staticmethod
    def _context(state: WorkflowState) -> ExecutionContext:
        return ExecutionContext.model_validate(state["context"])

    @staticmethod
    def _investigation(state: WorkflowState) -> InvestigationReport:
        return InvestigationReport.model_validate(state["investigation"])

    def _budget(self, state: WorkflowState) -> TokenBudget:
        usage = state.get("usage", {})
        return TokenBudget(
            self.limits.max_tokens_per_run,
            self.limits.max_cost_per_run_usd,
            used_tokens=usage.get("tokens", 0),
            used_cost_usd=usage.get("cost_usd", 0.0),
        )

    def _llm(self, state: WorkflowState, budget: TokenBudget) -> LLMCallContext:
        return LLMCallContext(
            tenant_id=self._context(state).tenant_id,
            trace_id=state.get("trace_id"),
            budget=budget,
        )


def _usage(budget: TokenBudget) -> dict[str, Any]:
    return {"tokens": budget.used_tokens, "cost_usd": round(budget.used_cost_usd, 6)}
