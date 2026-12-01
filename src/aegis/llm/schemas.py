# request/response models. standardized requests and responses.

from dataclasses import dataclass, field
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class TaskType(str, Enum):
    DIAGNOSIS = "diagnosis"
    RETRIEVAL_PLANNING = "retrieval_planning"
    RETRIEVAL_EVALUATION = "retrieval_evaluation"
    TOOL_PLANNING = "tool_planning"
    FINAL_RESPONSE = "final_response"


class ModelCapability(str, Enum):
    REASONING = "reasoning"
    STRUCTURED_OUTPUT = "structured_output"
    TOOL_CALLING = "tool_calling"
    VISION = "vision"
    LONG_CONTEXT = "long_context"
    STREAMING = "streaming"


class LLMRequest(BaseModel):
    system_prompt: str
    user_prompt: str

    task: TaskType

    temperature: float = 0.0
    max_tokens: int = 2000

    response_schema: dict[str, Any] | None = None

    metadata: dict[str, Any] = Field(default_factory=dict)


class TokenUsage(BaseModel):
    input_tokens: int = 0
    output_tokens: int = 0


@dataclass
class LLMToolCall:

    id: str
    name: str
    arguments: dict[str, Any]


@dataclass
class LLMResponse:
    """Provider-neutral response returned by every provider adapter."""

    # Parsed schema instance for structured output, otherwise the message text.
    content: Any

    provider: str
    model: str

    tool_calls: list[LLMToolCall] = field(
        default_factory=list
    )

    usage: dict[str, int] = field(
        default_factory=dict
    )

    parsing_error: str | None = None

    raw_response: Any = None