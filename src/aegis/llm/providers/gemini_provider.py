# Gemini provider.

from aegis.llm.base import BaseLLMProviderAdapter


class GeminiProviderAdapter(BaseLLMProviderAdapter):

    @property
    def provider_name(self) -> str:
        return "gemini"

    def _create_model(
        self,
        *,
        model_name: str,
        api_key: str,
        temperature: float,
        max_tokens: int,
        timeout: float,
    ):
        # Optional dependency: pip install langchain-google-genai
        from langchain_google_genai import ChatGoogleGenerativeAI

        return ChatGoogleGenerativeAI(
            model=model_name,
            google_api_key=api_key,
            temperature=temperature,
            max_output_tokens=max_tokens,
            timeout=timeout,
            max_retries=0,
        )