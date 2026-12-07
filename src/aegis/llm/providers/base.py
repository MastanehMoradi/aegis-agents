from abc import ABC, abstractmethod
from typing import Any

from langchain_core.language_models import BaseChatModel

from aegis.llm.schemas import LLMResponse, LLMToolCall, TokenUsage


class LLMProviderAdapter(ABC):
    """Provider-neutral contract used by the model router."""

    provider_name: str
    model_name: str

    # Errors worth retrying against the same provider (timeouts, 429s, 5xx).
    transient_errors: tuple[type[BaseException], ...] = (TimeoutError, ConnectionError)

    @abstractmethod
    async def generate(
        self,
        messages: list,
        *,
        response_schema: type | None = None,
        tools: list | None = None,
    ) -> LLMResponse: ...


class LangChainChatAdapter(LLMProviderAdapter):
    """Adapter for any LangChain chat model. SDK retries are disabled; the router retries."""

    def __init__(self, *, model_name: str, chat_model: BaseChatModel):
        self.model_name = model_name
        self.chat_model = chat_model

    async def generate(
        self,
        messages: list,
        *,
        response_schema: type | None = None,
        tools: list | None = None,
    ) -> LLMResponse:
        if response_schema is not None:
            model = self.chat_model.with_structured_output(
                response_schema,
                include_raw=True,
            )
            result = await model.ainvoke(messages)
            raw = result.get("raw")
            parsing_error = result.get("parsing_error")

            return LLMResponse(
                content=result.get("parsed"),
                provider=self.provider_name,
                model=self.model_name,
                usage=_extract_usage(raw),
                parsing_error=str(parsing_error) if parsing_error else None,
                raw_response=raw,
            )

        model = self.chat_model.bind_tools(tools) if tools else self.chat_model
        message = await model.ainvoke(messages)

        return LLMResponse(
            content=message.content,
            provider=self.provider_name,
            model=self.model_name,
            tool_calls=[
                LLMToolCall(id=call["id"], name=call["name"], arguments=call["args"])
                for call in getattr(message, "tool_calls", None) or []
            ],
            usage=_extract_usage(message),
            raw_response=message,
        )


def _extract_usage(message: Any) -> TokenUsage:
    metadata = getattr(message, "usage_metadata", None) or {}

    return TokenUsage(
        input_tokens=metadata.get("input_tokens", 0),
        output_tokens=metadata.get("output_tokens", 0),
    )
