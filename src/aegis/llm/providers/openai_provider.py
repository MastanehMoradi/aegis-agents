# OpenAI provider.

from langchain_openai import ChatOpenAI

from aegis.llm.base import BaseLLMProviderAdapter


class OpenAIProviderAdapter(BaseLLMProviderAdapter):

    @property
    def provider_name(self) -> str:
        return "openai"

    def _create_model(
        self,
        *,
        model_name: str,
        api_key: str,
        temperature: float,
        max_tokens: int,
        timeout: float,
    ):
        # Retries are handled by ReliableLLMClient, not the SDK.
        return ChatOpenAI(
            model=model_name,
            api_key=api_key,
            temperature=temperature,
            max_tokens=max_tokens,
            timeout=timeout,
            max_retries=0,
        )