from aegis.llm.config import ModelConfig, TaskRequirements
from aegis.llm.registry import ProviderExecutionRegistry
from aegis.llm.routing_policy import RoutingStrategy


class ModelSelector:

    def __init__(
        self,
        registry: ProviderExecutionRegistry,
        strategy: RoutingStrategy = RoutingStrategy.PRIORITY,
    ):
        self.registry = registry
        self.strategy = strategy

    def select_candidates(
        self,
        requirements: TaskRequirements,
    ) -> list[tuple[str, ModelConfig]]:

        candidates = []

        for profile, execution in (
            self.registry.list_executions().items()
        ):

            config = execution.config

            # 1. Check capabilities
            if not requirements.required_capabilities.issubset(
                config.capabilities
            ):
                continue

            # 2. Check context capacity
            if (
                requirements.max_input_tokens > 0
                and config.max_context_tokens > 0
                and config.max_context_tokens
                < requirements.max_input_tokens
            ):
                continue

            # 3. Check input token cost constraint
            max_cost = (
                requirements.max_cost_per_million_input_tokens
            )

            if (
                max_cost is not None
                and config.cost_per_million_input_tokens > max_cost
            ):
                continue

            candidates.append((profile, config))

        # 4. Rank suitable candidates
        candidates.sort(
            key=lambda item: self._rank(item[1], requirements)
        )

        return candidates

    def _rank(
        self,
        config: ModelConfig,
        requirements: TaskRequirements,
    ) -> tuple:

        cost = config.cost_per_million_input_tokens

        if (
            self.strategy != RoutingStrategy.PRIORITY
            or requirements.prefer_low_latency
        ):
            # No latency data yet; cheaper models are used as the fast tier.
            return (cost, config.priority)

        return (config.priority, cost)