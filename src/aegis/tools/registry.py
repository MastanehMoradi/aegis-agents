from typing import Any

from aegis.security.policy import ToolPolicy
from src.aegis.tools.definition import ToolDefinition
from src.aegis.tools.incident import get_incident
from src.aegis.tools.monitoring import (
    get_metrics,
    get_service_health,
    search_logs,
)
from src.aegis.tools.schemas import (
    GetIncidentArguments,
    GetMetricsArguments,
    GetServiceHealthArguments,
    SearchLogsArguments,
)

from collections.abc import Callable
from typing import Any

from src.aegis.tools.schemas import SearchRunbooksArguments
from src.aegis.tools.incident_memory_search import (
    create_incident_memory_search,
)
from src.aegis.tools.schemas import (
    SearchIncidentMemoryArguments,
)
from src.aegis.memory.repository import (
    IncidentMemoryRepository,
)


class ToolRegistry:

    def __init__(
        self,
        policy: ToolPolicy,
    ) -> None:

        self._tools: dict[str, ToolDefinition] = {}
        self._policy = policy

    def register(
        self,
        tool: ToolDefinition,
    ) -> None:

        self._tools[tool.name] = tool

    def get(
        self,
        name: str,
    ) -> ToolDefinition:

        tool = self._tools.get(name)

        if tool is None:
            raise ValueError(
                f"Tool '{name}' is not registered."
            )

        return tool

    def execute(
        self,
        name: str,
        arguments: dict[str, Any],
        *,
        approval_granted: bool = False,
    ) -> dict[str, Any]:

        tool = self.get(name)

        if not self._policy.can_execute(
            tool,
            approval_granted=approval_granted,
        ):
            raise PermissionError(
                f"Execution of tool '{name}' is not authorized."
            )

        validated_arguments = (
            tool.argument_model.model_validate(arguments)
        )

        return tool.function(
            **validated_arguments.model_dump()
        )

    def list_tools(self) -> list[ToolDefinition]:
        return list(self._tools.values())


def create_default_registry(
    runbook_search=None,
    incident_memory_search=None,
) -> ToolRegistry:
    
    registry = ToolRegistry(policy=ToolPolicy())

    registry.register(
        ToolDefinition(
            name="get_incident",
            description=(
                "Retrieve details about a specific incident."
            ),
            function=get_incident,
            argument_model=GetIncidentArguments,
            risk="low",
        )
    )

    registry.register(
        ToolDefinition(
            name="get_service_health",
            description=(
                "Retrieve the current health of a service."
            ),
            function=get_service_health,
            argument_model=GetServiceHealthArguments,
            risk="low",
        )
    )

    registry.register(
        ToolDefinition(
            name="search_logs",
            description=(
                "Search application logs for a service."
            ),
            function=search_logs,
            argument_model=SearchLogsArguments,
            risk="low",
        )
    )

    registry.register(
        ToolDefinition(
            name="get_metrics",
            description=(
                "Retrieve operational metrics for a service."
            ),
            function=get_metrics,
            argument_model=GetMetricsArguments,
            risk="low",
        )
    )

     # Register RAG only when the service is supplied.
    if runbook_search is not None:
        registry.register(
            ToolDefinition(
                name="search_runbooks",
                description=(
                    "Search internal operational runbooks for evidence "
                    "about service failures, symptoms, and investigation "
                    "procedures. Use this tool when internal procedures "
                    "or documented troubleshooting guidance are needed."
                ),
                function=runbook_search,
                argument_model=SearchRunbooksArguments,
                risk="low",
            )
        )

    if incident_memory_search is not None:
        registry.register(
            ToolDefinition(
                name="search_incident_memory",
                description=(
                    "Search previous incidents for the specified "
                    "service. Use historical records as supporting "
                    "evidence, not as proof of the current root cause."
                ),
                function=incident_memory_search,
                argument_model=SearchIncidentMemoryArguments,
                risk="low",
            )
        )
        
    return registry

    def openai_tools(self) -> list[dict[str, Any]]:
        return [
            tool.to_openai_tool()
            for tool in self._tools.values()
        ]