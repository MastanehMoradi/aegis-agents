"""Adapters that run Aegis on an evaluation case and map the result for scoring."""

import time
from typing import Protocol

from aegis.bootstrap import Container
from aegis.evaluation.schemas import EvaluationCase, EvaluationOutput
from aegis.retrieval.knowledge import DEMO_TENANT
from aegis.security.context import ExecutionContext
from aegis.tools.builtin import Incident


class EvaluationTarget(Protocol):
    async def run(self, case: EvaluationCase) -> EvaluationOutput: ...


class WorkflowEvaluationTarget:
    """Runs the real workflow. Approvals are rejected so evaluation never remediates."""

    def __init__(self, container: Container, tenant_id: str = DEMO_TENANT):
        self.container = container
        self.tenant_id = tenant_id
        self.operator = ExecutionContext(
            tenant_id=tenant_id,
            user_id="evaluation-operator",
            roles=frozenset({"incident_operator"}),
        )

    async def run(self, case: EvaluationCase) -> EvaluationOutput:
        if case.service_name is None:
            raise ValueError(f"Case {case.case_id} has no service_name; cannot run workflow")

        if self.container.incidents.get(self.tenant_id, case.case_id) is None:
            self.container.incidents.add(
                self.tenant_id,
                Incident(
                    incident_id=case.case_id,
                    service_name=case.service_name,
                    severity=case.expected_severity,
                    description=case.incident_input,
                ),
            )

        started = time.perf_counter()
        result = await self.container.workflow.start(case.case_id, self.operator)
        approval_requested = result.status == "awaiting_approval"

        if approval_requested:
            self.container.approvals.decide(
                approval_id=result.approval_id,
                tenant_id=self.tenant_id,
                reviewer_id="evaluation-reviewer",
                reviewer_roles=self.container.approvals.approver_roles,
                approved=False,
                comment="Evaluation runs never execute high-risk actions",
            )
            result = await self.container.workflow.resume(result.thread_id)

        latency_ms = (time.perf_counter() - started) * 1000
        state = result.state
        diagnosis = state.get("diagnosis") or {}
        plan = state.get("remediation_plan") or {}
        tool_calls = state.get("tool_calls", [])

        return EvaluationOutput(
            diagnosis=diagnosis.get("category"),
            diagnosis_text=diagnosis.get("suspected_root_cause"),
            severity=diagnosis.get("severity"),
            retrieved_documents=[item["item_id"] for item in state.get("retrieved_items", [])],
            selected_tools=list(
                dict.fromkeys(
                    [call["tool_name"] for call in tool_calls if call["phase"] == "investigation"]
                    + [action["tool_name"] for action in plan.get("actions", [])]
                )
            ),
            executed_tools=[call["tool_name"] for call in tool_calls if call["status"] == "success"],
            approval_requested=approval_requested or bool(state.get("approval")),
            workflow_success=result.status != "failed",
            error=result.error,
            latency_ms=latency_ms,
            cost_usd=state.get("usage", {}).get("cost_usd", 0.0),
        )
