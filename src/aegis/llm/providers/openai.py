from aegis.llm.config import ModelProfile
from aegis.llm.providers.base import LangChainChatAdapter


class OpenAIAdapter(LangChainChatAdapter):
    provider_name = "openai"

    def __init__(self, profile: ModelProfile, api_key: str):
        import openai
        from langchain_openai import ChatOpenAI

        self.transient_errors = (
            TimeoutError,
            ConnectionError,
            openai.APITimeoutError,
            openai.APIConnectionError,
            openai.RateLimitError,
            openai.InternalServerError,
        )

        super().__init__(
            model_name=profile.model_name,
            chat_model=ChatOpenAI(
                model=profile.model_name,
                api_key=api_key,
                temperature=profile.temperature,
                max_tokens=profile.max_tokens,
                max_retries=0,
            ),
        )
