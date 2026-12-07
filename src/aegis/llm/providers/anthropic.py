from aegis.llm.config import ModelProfile
from aegis.llm.providers.base import LangChainChatAdapter


class AnthropicAdapter(LangChainChatAdapter):
    provider_name = "anthropic"

    def __init__(self, profile: ModelProfile, api_key: str):
        try:
            import anthropic
            from langchain_anthropic import ChatAnthropic
        except ImportError as exc:
            raise ImportError(
                "Anthropic support requires: pip install 'aegis-agent[anthropic]'"
            ) from exc

        self.transient_errors = (
            TimeoutError,
            ConnectionError,
            anthropic.APITimeoutError,
            anthropic.APIConnectionError,
            anthropic.RateLimitError,
            anthropic.InternalServerError,
        )

        super().__init__(
            model_name=profile.model_name,
            chat_model=ChatAnthropic(
                model=profile.model_name,
                api_key=api_key,
                temperature=profile.temperature,
                max_tokens=profile.max_tokens,
                max_retries=0,
            ),
        )
