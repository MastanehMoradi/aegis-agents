from unittest.mock import AsyncMock

import pytest

from aegis.llm.config import ModelConfig
from aegis.llm.registry import ProviderExecutionRegistry
from aegis.llm.schemas import ModelCapability


@pytest.fixture
def registry() -> ProviderExecutionRegistry:

    registry = ProviderExecutionRegistry()

    registry.register(
        profile="openai_reasoning",
        config=ModelConfig(
            provider="openai",
            model_name="gpt-test",
            capabilities=frozenset({
                ModelCapability.REASONING,
                ModelCapability.STRUCTURED_OUTPUT,
                ModelCapability.TOOL_CALLING,
            }),
            priority=1,
        ),
        reliable_client=AsyncMock(),
    )

    registry.register(
        profile="anthropic_reasoning",
        config=ModelConfig(
            provider="anthropic",
            model_name="claude-test",
            capabilities=frozenset({
                ModelCapability.REASONING,
                ModelCapability.STRUCTURED_OUTPUT,
            }),
            priority=2,
        ),
        reliable_client=AsyncMock(),
    )

    registry.register(
        profile="gemini_without_structured_output",
        config=ModelConfig(
            provider="gemini",
            model_name="gemini-test",
            capabilities=frozenset({ModelCapability.REASONING}),
            priority=3,
        ),
        reliable_client=AsyncMock(),
    )

    return registry
