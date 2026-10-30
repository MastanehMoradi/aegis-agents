
from src.aegis.memory.models import IncidentMemory
from src.aegis.memory.repository import (
    IncidentMemoryRepository,
)


class IncidentMemoryService:
    def __init__(
        self,
        repository: IncidentMemoryRepository,
    ) -> None:
        self.repository = repository

    def retrieve_for_service(
        self,
        service_name: str,
    ) -> list[IncidentMemory]:
        return self.repository.find_by_service(
            service_name=service_name,
            limit=5,
        )
