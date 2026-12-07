"""LLM-backed agents through the real router, with a scripted provider instead of OpenAI."""

from dataclasses import replace

import pytest

from aegis.agents.models import DiagnosisReport, ProposedAction, ProposedPlan
from aegis.bootstrap import ConfigurationError, build_container
from aegis.llm.providers.base import LLMProviderAdapter
from aegis.llm.schemas import LLMResponse, TokenUsage
from aegis.retrieval.models import RetrievalPlan, RetrievalQuery


class ScriptedAdapter(LLMProviderAdapter):
    provider_name = "openai"
    model_name = "scripted"

    def __init__(self):
        self.prompts: list[str] = []

    async def generate(self, messages, *, response_schema=None, tools=None):
        self.prompts.append(messages[0][1])
        content = {
            RetrievalPlan: RetrievalPlan(
                needs_retrieval=True,
                queries=[
                    RetrievalQuery(
                        query="connection pool exhausted",
                        sources=["runbooks", "incident_history"],
                        purpose="guidance",
                    )
                ],
                rationale="pool errors in logs",
            ),
            DiagnosisReport: DiagnosisReport(
                incident_id="INC-4821",
                category="database_connection_pool_exhaustion",
                suspected_root_cause="Connection pool too small",
                severity="high",
                supporting_evidence_ids=["logs-2"],
                confidence=0.8,
                status="probable",
            ),
            ProposedPlan: ProposedPlan(
                actions=[
                    ProposedAction(
                        tool_name="rollback_deployment",
                        arguments={"service_name": "payment-service"},
                        reason="restore pool size",
                    ),
                    ProposedAction(tool_name="delete_incident", arguments={}, reason="cleanup"),
                ],
                rationale="rollback",
            ),
        }[response_schema]
        return LLMResponse(
            content=content,
            provider=self.provider_name,
            model=self.model_name,
            usage=TokenUsage(input_tokens=1000, output_tokens=200),
        )


@pytest.fixture
def adapter():
    return ScriptedAdapter()


@pytest.fixture
async def llm_container(settings, adapter):
    container = build_container(
        replace(settings, offline=False, api_keys={"openai": "test-key"}),
        provider_factories={"openai": lambda profile, key: adapter},
    )
    yield container
    await container.aclose()


async def test_llm_agents_run_through_router_with_budget_and_policy(llm_container, adapter, operator):
    result = await llm_container.workflow.start("INC-4821", operator)

    assert result.status == "awaiting_approval"
    assert result.state["diagnosis"]["supporting_evidence_ids"] == ["logs-2"]
    assert "retrieval planning agent" in adapter.prompts[0]

    plan = result.state["remediation_plan"]
    assert [a["tool_name"] for a in plan["actions"]] == ["rollback_deployment"]
    assert plan["actions"][0]["risk"] == "high"
    assert plan["rejected_actions"][0]["tool_name"] == "delete_incident"

    # 3 calls x 1200 tokens at gpt-4.1-mini prices from config/models.yaml
    assert result.state["usage"]["tokens"] == 3600
    assert result.state["usage"]["cost_usd"] == pytest.approx(3 * (1000 * 0.4 + 200 * 1.6) / 1e6)
    assert {r.task for r in llm_container.telemetry.llm_calls} == {
        "retrieval_planning",
        "diagnosis",
        "remediation_planning",
    }


async def test_run_fails_cleanly_when_token_budget_is_exhausted(settings, adapter, operator):
    container = build_container(
        replace(settings, offline=False, api_keys={"openai": "k"}, max_tokens_per_run=1500),
        provider_factories={"openai": lambda profile, key: adapter},
    )
    try:
        result = await container.workflow.start("INC-4821", operator)
    finally:
        await container.aclose()

    assert result.status == "failed"
    assert "BudgetExceededError" in result.error


def test_online_mode_without_api_keys_is_a_configuration_error(settings):
    with pytest.raises(ConfigurationError):
        build_container(replace(settings, offline=False, api_keys={}))
