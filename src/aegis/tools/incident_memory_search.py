from typing import Any

from src.aegis.memory.repository import (
    IncidentMemoryRepository,
)


def create_incident_memory_search(
    repository: IncidentMemoryRepository,
):
    def search_incident_memory(
        service_name: str,
    ) -> dict[str, Any]:
        memories = repository.find_by_service(
            service_name=service_name,
            limit=5,
        )

        return {
            "service_name": service_name,
            "historical_incidents": [
                memory.model_dump()
                for memory in memories
            ],
            "count": len(memories),
        }

    return search_incident_memory