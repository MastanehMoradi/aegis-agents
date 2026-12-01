"""Tools used by the Aegis incident response agent."""

from langchain_core.tools import BaseTool, tool

from aegis.tools.schemas import SearchIncidentHistoryInput


def create_search_incident_history_tool(incident_service) -> BaseTool:

    @tool(args_schema=SearchIncidentHistoryInput)
    async def search_incident_history(
        incident_id: str,
    ) -> str:
        """Search historical incidents using an incident ID."""

        return await incident_service.search(incident_id)

    return search_incident_history