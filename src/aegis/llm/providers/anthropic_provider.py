# Anthropic provider.

from aegis.llm.base import BaseLLMProviderAdapter


class AnthropicProviderAdapter(BaseLLMProviderAdapter):

    @property
    def provider_name(self) -> str:
        return "anthropic"

    def _create_model(
        self,
        *,
        model_name: str,
        api_key: str,
        temperature: float,
        max_tokens: int,
        timeout: float,
    ):
        # Optional dependency: pip install langchain-anthropic
        return ChatAnthropic(
            model=model_name,
            api_key=api_key,
            temperature=temperature,
            max_tokens=max_tokens,
            timeout=timeout,
            max_retries=0,
        )
