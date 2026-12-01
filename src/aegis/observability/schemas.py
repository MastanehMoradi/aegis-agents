from datetime import datetime, timezone
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class LLMCallTelemetry(BaseModel):
    model_config = ConfigDict(extra="forbid")

    event_id: str
    run_id: str
    incident_id: str

    agent_name: str
    provider: str
    model_name: str

    prompt_id: str | None = None
    prompt_version: str | None = None

    input_tokens: int = Field(ge=0)
    output_tokens: int = Field(ge=0)

    cached_input_tokens: int = Field(default=0, ge=0)
    reasoning_tokens: int | None = Field(default=None, ge=0)

    latency_ms: float = Field(ge=0)

    status: Literal["success", "failure"]
    retry_count: int = Field(default=0, ge=0)

    error_type: str | None = None

    timestamp: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )

    cost_usd: float = Field(default=0.0, ge=0)