from typing import Any

from aegis.security.policy import ToolPolicy
from aegis.tools.definition import ToolDefinition
from aegis.tools.incident import get_incident
from aegis.tools.monitoring import get_metrics, get_service_health, search_logs
from aegis.tools.schemas import (
    GetIncidentArguments,
    GetMetricsArguments,
    GetServiceHealthArguments,
    SearchLogsArguments,
)


class ToolRegistry:
    """Looks up tools, enforces policy, validates arguments, and executes them."""

    def __init__(self, policy: ToolPolicy | None = None) -> None:
        self._tools: dict[str, ToolDefinition] = {}
        self._policy = policy or ToolPolicy()

    def register(self, tool: ToolDefinition) -> None:
        if tool.name in self._tools:
            raise ValueError(f"Tool '{tool.name}' is already registered.")

        self._tools[tool.name] = tool

    def get(self, name: str) -> ToolDefinition:
        tool = self._tools.get(name)

        if tool is None:
            raise ValueError(f"Tool '{name}' is not registered.")

        return tool

    def list_tools(self) -> list[ToolDefinition]:
        return list(self._tools.values())

    def execute(
        self,
        name: str,
        arguments: dict[str, Any],
        *,
        approval_granted: bool = False,
    ) -> dict[str, Any]:
        tool = self.get(name)

        if not self._policy.can_execute(
            tool, approval_granted=approval_granted
        ):
            raise PermissionError(
                f"Execution of tool '{name}' is not authorized."
            )

        validated = tool.argument_model.model_validate(arguments)
        return tool.function(**validated.model_dump())


def create_default_registry() -> ToolRegistry:
    registry = ToolRegistry()

    registry.register(
        ToolDefinition(
            name="get_incident",
            description="Retrieve details about a specific incident.",
            function=get_incident,
            argument_model=GetIncidentArguments,
        )
    )
    registry.register(
        ToolDefinition(
            name="get_service_health",
            description="Retrieve the current health of a service.",
            function=get_service_health,
            argument_model=GetServiceHealthArguments,
        )
    )
    registry.register(
        ToolDefinition(
            name="get_metrics",
            description="Retrieve operational metrics for a service.",
            function=get_metrics,
            argument_model=GetMetricsArguments,
        )
    )
    registry.register(
        ToolDefinition(
            name="search_logs",
            description="Search application logs for a service.",
            function=search_logs,
            argument_model=SearchLogsArguments,
        )
    )

    return registry
