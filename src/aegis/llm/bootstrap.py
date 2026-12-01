import os

from aegis.llm.base import BaseLLMProviderAdapter
from aegis.llm.config import (
    API_KEY_ENV_VARS,
    MODEL_CONFIGS,
    PROVIDER_LIMITS,
    ModelConfig,
    ProviderLimits,
)
from aegis.llm.execution_factory import ReliableExecutionFactory
from aegis.llm.model_selector import ModelSelector
from aegis.llm.providers.anthropic_provider import AnthropicProviderAdapter
from aegis.llm.providers.gemini_provider import GeminiProviderAdapter
from aegis.llm.providers.openai_provider import OpenAIProviderAdapter
from aegis.llm.registry import ProviderExecutionRegistry
from aegis.llm.router import LLMRouter
from aegis.llm.routing_policy import RoutingStrategy
from aegis.observability.metrics import AegisMetrics

PROVIDER_ADAPTERS: dict[str, type[BaseLLMProviderAdapter]] = {
    "openai": OpenAIProviderAdapter,
    "anthropic": AnthropicProviderAdapter,
    "gemini": GeminiProviderAdapter,
}


def create_execution_registry(
    metrics: AegisMetrics | None = None,
    api_keys: dict[str, str] | None = None,
    model_configs: dict[str, ModelConfig] = MODEL_CONFIGS,
) -> ProviderExecutionRegistry:

    if api_keys is None:
        api_keys = {
            provider: key
            for provider, env_var in API_KEY_ENV_VARS.items()
            if (key := os.getenv(env_var))
        }

    registry = ProviderExecutionRegistry()
    factory = ReliableExecutionFactory(metrics=metrics)

    for profile, config in model_configs.items():

        api_key = api_keys.get(config.provider)

        # Profiles without a key are not registered, so the selector skips them.
        if not api_key:
            continue

        adapter = PROVIDER_ADAPTERS[config.provider](
            model_name=config.model_name,
            api_key=api_key,
            temperature=config.temperature,
            max_tokens=config.max_tokens,
            timeout=config.timeout,
        )

        registry.register(
            profile=profile,
            config=config,
            reliable_client=factory.create(
                adapter=adapter,
                limits=PROVIDER_LIMITS.get(
                    config.provider,
                    ProviderLimits(),
                ),
            ),
        )

    return registry


def create_llm_router(
    metrics: AegisMetrics | None = None,
    api_keys: dict[str, str] | None = None,
    strategy: RoutingStrategy = RoutingStrategy.PRIORITY,
) -> LLMRouter:

    registry = create_execution_registry(metrics, api_keys)

    return LLMRouter(
        registry=registry,
        selector=ModelSelector(registry, strategy),
    )
