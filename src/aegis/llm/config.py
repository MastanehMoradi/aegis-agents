"""Model profiles and per-task routing policies (loaded from config/models.yaml)."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from aegis.llm.schemas import ModelCapability, TaskType
from aegis.reliability.resilience import ReliabilityPolicy

ProviderName = Literal["openai", "anthropic", "gemini"]


class ModelProfile(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    provider: ProviderName
    model_name: str
    capabilities: frozenset[ModelCapability] = frozenset()
    priority: int = 100
    temperature: float = 0.0
    max_tokens: int = Field(default=4000, gt=0)
    max_context_tokens: int = Field(default=0, ge=0)
    input_cost_per_million: float = Field(default=0.0, ge=0)
    output_cost_per_million: float = Field(default=0.0, ge=0)
    reliability: ReliabilityPolicy = ReliabilityPolicy(
        timeout_seconds=60,
        requests_per_minute=60,
    )


class TaskPolicy(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    required_capabilities: frozenset[ModelCapability] = frozenset()
    prompt_id: str
    prompt_version: str
    max_input_tokens: int = Field(default=0, ge=0)
    max_input_cost_per_million: float | None = None
    prefer_low_cost: bool = False
    # Reserved against the tenant quota before each call; reconciled afterwards.
    estimated_tokens: int = Field(default=2_000, gt=0)


class ModelsConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    profiles: dict[str, ModelProfile]
    tasks: dict[TaskType, TaskPolicy]
