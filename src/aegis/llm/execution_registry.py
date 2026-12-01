from aegis.reliability.llm_client import ReliableLLMClient


class ProviderExecutionRegistry:

    def __init__(self):
        self._clients = {}

    def register(
        self,
        provider_name: str,
        model_name: str,
        client: ReliableLLMClient,
    ):
        key = (provider_name, model_name)

        self._clients[key] = client

    def get(
        self,
        provider_name: str,
        model_name: str,
    ) -> ReliableLLMClient:

        key = (provider_name, model_name)

        if key not in self._clients:
            raise ValueError(
                f"No execution client registered for {key}"
            )

        return self._clients[key]