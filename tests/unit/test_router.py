import pytest

from aegis.llm.config import ModelProfile, TaskPolicy
from aegis.llm.errors import AllProvidersUnavailableError
from aegis.llm.providers.base import LLMProviderAdapter
from aegis.llm.registry import ProviderRegistry
from aegis.llm.router import ModelRouter
from aegis.llm.schemas import LLMCallContext, LLMResponse, ModelCapability, TaskType, TokenUsage
from aegis.observability.telemetry import Telemetry
from aegis.reliability.budgets import BudgetExceededError, TokenBudget
from aegis.reliability.resilience import ReliabilityPolicy

REASONING = frozenset({ModelCapability.REASONING, ModelCapability.STRUCTURED_OUTPUT})


class FakeAdapter(LLMProviderAdapter):

    def __init__(self, provider: str, *, fail: bool = False):
        self.provider_name = provider
        self.model_name = f"{provider}-model"
        self.fail = fail
        self.calls = 0

    async def generate(self, messages, *, response_schema=None, tools=None):
        self.calls += 1
        if self.fail:
            raise ConnectionError("provider down")
        return LLMResponse(
            content="answer",
            provider=self.provider_name,
            model=self.model_name,
            usage=TokenUsage(input_tokens=1_000_000, output_tokens=0),
        )


def make_router(*adapters_and_profiles):
    registry = ProviderRegistry()
    for name, adapter, profile in adapters_and_profiles:
        registry.register(name, profile, adapter)

    return ModelRouter(
        registry,
        {TaskType.DIAGNOSIS: TaskPolicy(required_capabilities=REASONING, prompt_id="diagnosis", prompt_version="v3")},
        telemetry=Telemetry(),
    )


def profile(provider, priority, capabilities=REASONING, cost=1.0):
    return ModelProfile(
        provider=provider,
        model_name=f"{provider}-model",
        capabilities=capabilities,
        priority=priority,
        input_cost_per_million=cost,
        reliability=ReliabilityPolicy(max_attempts=1, timeout_seconds=1),
    )


async def test_router_skips_models_without_required_capabilities():
    weak = FakeAdapter("gemini")
    strong = FakeAdapter("anthropic")
    router = make_router(
        ("weak", weak, profile("gemini", 1, frozenset({ModelCapability.REASONING}))),
        ("strong", strong, profile("anthropic", 2)),
    )

    response = await router.generate(TaskType.DIAGNOSIS, [("human", "hi")])

    assert response.profile == "strong"
    assert weak.calls == 0


async def test_router_falls_back_to_next_provider_and_records_cost():
    primary = FakeAdapter("openai", fail=True)
    fallback = FakeAdapter("anthropic")
    router = make_router(
        ("primary", primary, profile("openai", 1)),
        ("fallback", fallback, profile("anthropic", 2, cost=3.0)),
    )
    budget = TokenBudget(max_tokens=10_000_000)

    response = await router.generate(
        TaskType.DIAGNOSIS, [("human", "hi")], context=LLMCallContext(budget=budget)
    )

    assert response.provider == "anthropic"
    assert response.cost_usd == pytest.approx(3.0)
    assert budget.used_cost_usd == pytest.approx(3.0)
    assert [r.status for r in router.telemetry.llm_calls] == ["failure", "success"]


async def test_router_raises_when_all_providers_fail():
    router = make_router(("only", FakeAdapter("openai", fail=True), profile("openai", 1)))

    with pytest.raises(AllProvidersUnavailableError, match="provider down"):
        await router.generate(TaskType.DIAGNOSIS, [("human", "hi")])


async def test_exhausted_budget_blocks_call_before_any_provider():
    adapter = FakeAdapter("openai")
    router = make_router(("only", adapter, profile("openai", 1)))
    budget = TokenBudget(max_tokens=10, used_tokens=10)

    with pytest.raises(BudgetExceededError):
        await router.generate(TaskType.DIAGNOSIS, [("human", "hi")], context=LLMCallContext(budget=budget))
    assert adapter.calls == 0
