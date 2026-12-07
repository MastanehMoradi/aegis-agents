"""Provider registry: one reliable execution per configured model profile."""

import logging
from collections.abc import Callable
from dataclasses import dataclass

from aegis.llm.config import ModelProfile, ModelsConfig
from aegis.llm.providers.base import LLMProviderAdapter
from aegis.reliability.resilience import ResilientExecutor

logger = logging.getLogger(__name__)

AdapterFactory = Callable[[ModelProfile, str], LLMProviderAdapter]


def _openai(profile: ModelProfile, api_key: str) -> LLMProviderAdapter:
    from aegis.llm.providers.openai import OpenAIAdapter

    return OpenAIAdapter(profile, api_key)


def _anthropic(profile: ModelProfile, api_key: str) -> LLMProviderAdapter:
    from aegis.llm.providers.anthropic import AnthropicAdapter

    return AnthropicAdapter(profile, api_key)


def _gemini(profile: ModelProfile, api_key: str) -> LLMProviderAdapter:
    from aegis.llm.providers.gemini import GeminiAdapter

    return GeminiAdapter(profile, api_key)


PROVIDER_FACTORIES: dict[str, AdapterFactory] = {
    "openai": _openai,
    "anthropic": _anthropic,
    "gemini": _gemini,
}


@dataclass
class RegisteredModel:
    profile: str
    config: ModelProfile
    adapter: LLMProviderAdapter
    # Each profile has its own breaker, rate limiter and concurrency limit.
    executor: ResilientExecutor


class ProviderRegistry:

    def __init__(self) -> None:
        self._models: dict[str, RegisteredModel] = {}

    def register(
        self,
        profile: str,
        config: ModelProfile,
        adapter: LLMProviderAdapter,
    ) -> RegisteredModel:
        if profile in self._models:
            raise ValueError(f"Profile already registered: {profile}")

        model = RegisteredModel(
            profile=profile,
            config=config,
            adapter=adapter,
            executor=ResilientExecutor(
                config.reliability,
                retryable=adapter.transient_errors,
            ),
        )
        self._models[profile] = model
        return model

    def get(self, profile: str) -> RegisteredModel:
        try:
            return self._models[profile]
        except KeyError:
            raise ValueError(f"Unknown model profile: {profile}") from None

    def list(self) -> list[RegisteredModel]:
        return list(self._models.values())

    def __len__(self) -> int:
        return len(self._models)

    @classmethod
    def from_config(
        cls,
        config: ModelsConfig,
        api_keys: dict[str, str],
        factories: dict[str, AdapterFactory] = PROVIDER_FACTORIES,
    ) -> "ProviderRegistry":
        registry = cls()

        for profile, model_config in config.profiles.items():
            api_key = api_keys.get(model_config.provider)

            # Profiles without credentials are skipped, so routing ignores them.
            if not api_key:
                continue

            try:
                adapter = factories[model_config.provider](model_config, api_key)
            except ImportError as exc:
                logger.warning("Skipping profile %s: %s", profile, exc)
                continue

            registry.register(profile, model_config, adapter)

        return registry
