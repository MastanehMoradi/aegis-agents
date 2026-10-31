from langchain_core.tools import tool

from aegis.tools.registry import ToolRegistry


def build_investigation_tools(
    registry: ToolRegistry,
):

    @tool
    def get_incident(incident_id: str) -> dict:
        """Retrieve incident details using its incident ID."""

        return registry.execute(
            "get_incident",
            {"incident_id": incident_id},
        )

    @tool
    def get_service_health(service_name: str) -> dict:
        """Retrieve the health status of a service."""

        return registry.execute(
            "get_service_health",
            {"service_name": service_name},
        )

    @tool
    def get_metrics(service_name: str) -> dict:
        """Retrieve performance metrics for a service."""

        return registry.execute(
            "get_metrics",
            {"service_name": service_name},
        )

    @tool
    def search_logs(
        service_name: str,
        keyword: str,
    ) -> dict:
        """Search application logs for a keyword."""

        return registry.execute(
            "search_logs",
            {
                "service_name": service_name,
                "keyword": keyword,
            },
        )

    return [
        get_incident,
        get_service_health,
        get_metrics,
        search_logs,
    ]