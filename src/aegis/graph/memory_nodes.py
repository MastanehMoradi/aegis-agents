from typing import Any

from aegis.graph.multi_agent_state import MultiAgentState


class MemoryNodes:

    def __init__(self, memory_store):
        self.memory_store = memory_store

    def retrieve_memory_node(
        self,
        state: MultiAgentState
    ) -> dict[str, Any]:

        investigation = state.get("investigation", {})

        service_name = investigation.get("service_name")

        if not service_name:
            return {
                "historical_memories": []
            }

        # Extract symptoms from current investigation.
        symptoms = []

        for evidence in investigation.get("evidence", []):
            description = evidence.get("description", "")
            if description:
                symptoms.append(description)

        memories = self.memory_store.search_by_symptoms(
            service_name=service_name,
            symptoms=symptoms,
            limit=5
        )

        return {
            "historical_memories": [
                memory.model_dump(mode="json")
                for memory in memories
            ]
        }