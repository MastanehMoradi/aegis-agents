# provider registry.provider and model registration

from dataclasses import dataclass

from aegis.llm.config import ModelConfig
from aegis.reliability.llm_client import ReliableLLMClient


@dataclass
class RegisteredExecution:

    config: ModelConfig

    reliable_client: ReliableLLMClient


class ProviderExecutionRegistry:

    def __init__(self):

        self._executions: dict[
            str,
            RegisteredExecution
        ] = {}

    def register(
        self,
        profile: str,
        config: ModelConfig,
        reliable_client: ReliableLLMClient,
    ):

        if profile in self._executions:
            raise ValueError(
                f"Profile already registered: {profile}"
            )

        self._executions[profile] = RegisteredExecution(
            config=config,
            reliable_client=reliable_client,
        )

    def get(self, profile: str) -> RegisteredExecution:

        execution = self._executions.get(profile)

        if execution is None:
            raise ValueError(
                f"Unknown execution profile: {profile}"
            )

        return execution

    def has(self, profile: str) -> bool:

        return profile in self._executions

    def list_executions(self) -> dict[str, RegisteredExecution]:

        return self._executions.copy()