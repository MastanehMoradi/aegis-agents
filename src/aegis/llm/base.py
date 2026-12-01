# common provider contract.

from abc import ABC, abstractmethod
from typing import Any

from langchain_core.language_models import BaseChatModel

from aegis.llm.schemas import LLMResponse, LLMToolCall


class BaseLLMProviderAdapter(ABC):
    """Translates provider-neutral calls into one provider's API."""

    def __init__(
        self,
        *,
        model_name: str,
        api_key: str,
        temperature: float = 0.0,
        max_tokens: int = 4000,
        timeout: float = 60.0,
    ):
        self.model_name = model_name
        self.llm = self._create_model(
            model_name=model_name,
            api_key=api_key,
            temperature=temperature,
            max_tokens=max_tokens,
            timeout=timeout,
        )

    @property
    @abstractmethod
    def provider_name(self) -> str:
        pass

    @abstractmethod
    def _create_model(
        self,
        *,
        model_name: str,
        api_key: str,
        temperature: float,
        max_tokens: int,
        timeout: float,
    ) -> BaseChatModel:
        pass

    async def ainvoke(
        self,
        messages: list,
        *,
        output_schema: Any = None,
        tools: list | None = None,
    ) -> LLMResponse:

        model = self.llm

        if output_schema is not None:
            model = model.with_structured_output(
                output_schema,
                include_raw=True,
            )
        elif tools:
            model = model.bind_tools(tools)

        response = await model.ainvoke(messages)

        if output_schema is not None:

            raw_response = response.get("raw")
            parsing_error = response.get("parsing_error")

            return LLMResponse(
                content=response.get("parsed"),
                provider=self.provider_name,
                model=self.model_name,
                usage=self._extract_usage(raw_response),
                parsing_error=(
                    str(parsing_error) if parsing_error else None
                ),
                raw_response=raw_response,
            )

        return LLMResponse(
            content=response.content,
            provider=self.provider_name,
            model=self.model_name,
            tool_calls=self._extract_tool_calls(response),
            usage=self._extract_usage(response),
            raw_response=response,
        )

    @staticmethod
    def _extract_tool_calls(response) -> list[LLMToolCall]:

        return [
            LLMToolCall(
                id=call["id"],
                name=call["name"],
                arguments=call["args"],
            )
            for call in getattr(response, "tool_calls", None) or []
        ]

    @staticmethod
    def _extract_usage(response) -> dict[str, int]:

        metadata = getattr(
            response,
            "usage_metadata",
            None,
        )

        if not metadata:
            return {}

        return {
            "input_tokens": metadata.get("input_tokens", 0),
            "output_tokens": metadata.get("output_tokens", 0),
        }