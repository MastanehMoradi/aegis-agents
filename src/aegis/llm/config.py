# LLM configuration.environment-driven configuration

import os
from dataclasses import dataclass, field

from aegis.llm.schemas import ModelCapability, TaskType


@dataclass(frozen=True)
class ModelConfig:
    provider: str
    model_name: str
    temperature: float = 0.0
    max_tokens: int = 4000
    timeout: float = 60.0
    capabilities: frozenset[ModelCapability] = field(
        default_factory=frozenset
    )
    cost_per_million_input_tokens: float = 0.0
    cost_per_million_output_tokens: float = 0.0
    max_context_tokens: int = 0
    priority: int = 100

@dataclass(frozen=True)
class TaskRequirements:
    task: TaskType
    required_capabilities: frozenset[ModelCapability]
    max_input_tokens: int = 0
    max_cost_per_million_input_tokens: float | None = None
    prefer_low_latency: bool = False

@dataclass(frozen=True)
class ProviderLimits:
    requests_per_minute: int = 60
    max_concurrent: int = 5
    failure_threshold: int = 3
    recovery_timeout: float = 30.0


# The selector picks profiles by task requirements, then ranks by priority.
MODEL_CONFIGS: dict[str, ModelConfig] = {
    "openai_reasoning": ModelConfig(
        provider="openai",
        model_name=os.getenv("AEGIS_OPENAI_MODEL", "gpt-4.1-mini"),

        capabilities=frozenset({
            ModelCapability.REASONING,
            ModelCapability.STRUCTURED_OUTPUT,
            ModelCapability.TOOL_CALLING,
        }),

        priority=1,
    ),

    "anthropic_reasoning": ModelConfig(
        provider="anthropic",
        model_name=os.getenv("AEGIS_ANTHROPIC_MODEL", "claude-sonnet-4-5"),

        capabilities=frozenset({
            ModelCapability.REASONING,
            ModelCapability.STRUCTURED_OUTPUT,
            ModelCapability.TOOL_CALLING,
        }),

        priority=2,
    ),

    "gemini_fast": ModelConfig(
        provider="gemini",
        model_name=os.getenv("AEGIS_GEMINI_MODEL", "gemini-2.5-flash"),

        capabilities=frozenset({
            ModelCapability.REASONING,
            ModelCapability.STRUCTURED_OUTPUT,
        }),

        priority=3,
    ),
}

PROVIDER_LIMITS: dict[str, ProviderLimits] = {
    "openai": ProviderLimits(requests_per_minute=500),
    "anthropic": ProviderLimits(requests_per_minute=50),
    "gemini": ProviderLimits(requests_per_minute=60),
}

API_KEY_ENV_VARS: dict[str, str] = {
    "openai": "OPENAI_API_KEY",
    "anthropic": "ANTHROPIC_API_KEY",
    "gemini": "GOOGLE_API_KEY",
}


TASK_POLICIES = {

    TaskType.DIAGNOSIS: TaskRequirements(
        task=TaskType.DIAGNOSIS,

        required_capabilities=frozenset({
            ModelCapability.REASONING,
            ModelCapability.STRUCTURED_OUTPUT,
        }),

        max_input_tokens=12000,
        prefer_low_latency=False,
    ),

    TaskType.RETRIEVAL_PLANNING: TaskRequirements(
        task=TaskType.RETRIEVAL_PLANNING,

        required_capabilities=frozenset({
            ModelCapability.STRUCTURED_OUTPUT,
        }),

        max_input_tokens=6000,
        prefer_low_latency=True,
    ),

    TaskType.TOOL_PLANNING: TaskRequirements(
        task=TaskType.TOOL_PLANNING,

        required_capabilities=frozenset({
            ModelCapability.TOOL_CALLING,
            ModelCapability.STRUCTURED_OUTPUT,
        }),

        max_input_tokens=8000,
    ),

    TaskType.RETRIEVAL_EVALUATION: TaskRequirements(
        task=TaskType.RETRIEVAL_EVALUATION,

        required_capabilities=frozenset({
            ModelCapability.STRUCTURED_OUTPUT,
        }),

        max_input_tokens=4000,
        prefer_low_latency=True,
    ),
}