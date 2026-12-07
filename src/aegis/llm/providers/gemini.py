from aegis.llm.config import ModelProfile
from aegis.llm.providers.base import LangChainChatAdapter


class GeminiAdapter(LangChainChatAdapter):
    provider_name = "gemini"

    def __init__(self, profile: ModelProfile, api_key: str):
        try:
            from langchain_google_genai import ChatGoogleGenerativeAI
        except ImportError as exc:
            raise ImportError(
                "Gemini support requires: pip install 'aegis-agent[gemini]'"
            ) from exc

        super().__init__(
            model_name=profile.model_name,
            chat_model=ChatGoogleGenerativeAI(
                model=profile.model_name,
                google_api_key=api_key,
                temperature=profile.temperature,
                max_output_tokens=profile.max_tokens,
                max_retries=0,
            ),
        )
