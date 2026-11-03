from datetime import datetime, timezone
from typing import Any

from pydantic import BaseModel, Field


class SpanRecord(BaseModel):

    trace_id: str
    span_id: str
    parent_span_id: str | None = None

    operation: str
    agent_name: str | None = None

    started_at: datetime
    ended_at: datetime | None = None

    duration_ms: float | None = None

    status: str = "running"
    error: str | None = None

    attributes: dict[str, Any] = Field(
        default_factory=dict
    )


class LLMUsage(BaseModel):

    trace_id: str
    span_id: str

    model: str

    input_tokens: int = 0
    output_tokens: int = 0

    estimated_cost_usd: float = 0.0