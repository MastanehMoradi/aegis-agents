"""Planning agent: proposes remediation actions. It never executes them."""

import json

from aegis.agents.base import untrusted_block
from aegis.agents.models import (
    DiagnosisReport,
    InvestigationReport,
    ProposedAction,
    ProposedPlan,
)
from aegis.llm.errors import InvalidModelOutputError
from aegis.llm.router import ModelRouter
from aegis.llm.schemas import LLMCallContext, TaskType
from aegis.tools.registry import ToolRegistry


class LLMPlanningAgent:

    def __init__(
        self,
        router: ModelRouter,
        system_prompt: str,
        tools: ToolRegistry,
    ):
        self.router = router
        self.system_prompt = system_prompt
        self.tools = tools

    async def plan(
        self,
        diagnosis: DiagnosisReport,
        investigation: InvestigationReport,
        retrieval_context: str,
        *,
        llm: LLMCallContext,
    ) -> ProposedPlan:
        content = "\n\n".join(
            [
                "AVAILABLE TOOLS:\n" + json.dumps(self.tools.describe(), indent=2),
                "DIAGNOSIS:\n" + diagnosis.model_dump_json(indent=2),
                untrusted_block("current_investigation", investigation.model_dump_json(indent=2)),
                untrusted_block("retrieved_context", retrieval_context),
            ]
        )

        response = await self.router.generate(
            TaskType.REMEDIATION_PLANNING,
            [("system", self.system_prompt), ("human", content)],
            response_schema=ProposedPlan,
            context=llm,
        )

        if not isinstance(response.content, ProposedPlan):
            raise InvalidModelOutputError("Planning model returned no structured plan")

        return response.content


class RuleBasedPlanningAgent:

    async def plan(
        self,
        diagnosis: DiagnosisReport,
        investigation: InvestigationReport,
        retrieval_context: str,
        *,
        llm: LLMCallContext,
    ) -> ProposedPlan:
        service = investigation.service_name
        if diagnosis.status == "inconclusive":
            return ProposedPlan(actions=[], rationale="No safe remediation identified.")

        verify = ProposedAction(
            tool_name="get_service_health",
            arguments={"service_name": service},
            reason="Confirm current health before remediation",
        )

        if diagnosis.category == "database_connection_pool_exhaustion":
            return ProposedPlan(
                actions=[
                    verify,
                    ProposedAction(
                        tool_name="rollback_deployment",
                        arguments={"service_name": service},
                        reason="Rollback may restore the previous connection-pool configuration",
                    ),
                ],
                rationale="Known remediation for connection pool exhaustion.",
            )

        if diagnosis.category == "memory_exhaustion":
            return ProposedPlan(
                actions=[
                    verify,
                    ProposedAction(
                        tool_name="restart_service",
                        arguments={"service_name": service},
                        reason="Restart restores memory headroom while the leak is investigated",
                    ),
                ],
                rationale="Known mitigation for memory exhaustion.",
            )

        if diagnosis.category == "upstream_dependency_failure":
            return ProposedPlan(
                actions=[],
                rationale="The fault is in an upstream dependency; escalate to its owners "
                "instead of changing this service.",
            )

        return ProposedPlan(actions=[], rationale="No safe remediation identified.")
