from dataclasses import dataclass, field
from enum import Enum
from typing import Any

from aegis.reliability.budgets import TokenBudget


class TaskType(str, Enum):
    DIAGNOSIS = "diagnosis"
    RETRIEVAL_PLANNING = "retrieval_planning"
    REMEDIATION_PLANNING = "remediation_planning"
    EVALUATION = "evaluation"


class ModelCapability(str, Enum):
    REASONING = "reasoning"
    STRUCTURED_OUTPUT = "structured_output"
    TOOL_CALLING = "tool_calling"
    LONG_CONTEXT = "long_context"


@dataclass
class LLMToolCall:
    id: str
    name: str
    arguments: dict[str, Any]


@dataclass
class TokenUsage:
    input_tokens: int = 0
    output_tokens: int = 0

    @property
    def total_tokens(self) -> int:
        return self.input_tokens + self.output_tokens


@dataclass
class LLMResponse:
    """Provider-neutral response returned by every provider adapter."""

    # Parsed schema instance for structured output, otherwise the message text.
    content: Any
    provider: str
    model: str
    profile: str = ""
    tool_calls: list[LLMToolCall] = field(default_factory=list)
    usage: TokenUsage = field(default_factory=TokenUsage)
    cost_usd: float = 0.0
    parsing_error: str | None = None
    raw_response: Any = None


@dataclass
class LLMCallContext:
    """Per-run information the router needs for budgets, quotas and tracing."""

    tenant_id: str | None = None
    trace_id: str | None = None
    budget: TokenBudget | None = None
