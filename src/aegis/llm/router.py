# model routing.model selection and fallback.

from aegis.llm.config import TASK_POLICIES
from aegis.llm.errors import (
    AllProvidersUnavailableError,
    ProviderUnavailableError,
)
from aegis.llm.model_selector import ModelSelector
from aegis.llm.registry import ProviderExecutionRegistry
from aegis.llm.schemas import LLMResponse, TaskType
from aegis.reliability.token_budget import TokenBudget


class LLMRouter:

    def __init__(
        self,
        registry: ProviderExecutionRegistry,
        selector: ModelSelector,
    ):

        self.registry = registry
        self.selector = selector

    async def ainvoke(
        self,
        messages: list,
        *,
        task: TaskType,
        budget: TokenBudget | None = None,
        response_schema: type | None = None,
        tools: list | None = None,
    ) -> LLMResponse:

        requirements = TASK_POLICIES[task]

        candidates = self.selector.select_candidates(
            requirements
        )

        if not candidates:
            raise AllProvidersUnavailableError(
                f"No suitable models registered for task: {task}"
            )

        errors = []

        # Candidates are ranked; later ones act as fallbacks.
        for profile, config in candidates:

            execution = self.registry.get(profile)

            try:

                return await execution.reliable_client.ainvoke(
                    messages,
                    budget=budget,
                    response_schema=response_schema,
                    tools=tools,
                )

            except ProviderUnavailableError as exc:

                errors.append(
                    f"{profile} ({config.provider}/{config.model_name}): {exc}"
                )

        raise AllProvidersUnavailableError(
            "; ".join(errors)
        )
