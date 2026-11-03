from collections.abc import Callable

from aegis.retrieval.models import RetrievalPlan


class RetrievalExecutor:

    def __init__(
        self,
        search_runbooks: Callable,
        memory_store
    ):
        self.search_runbooks = search_runbooks
        self.memory_store = memory_store

    def execute(
        self,
        plan: RetrievalPlan,
        current_service: str
    ):

        results = []

        for query in plan.queries:

            if (
                query.service_name is not None
                and query.service_name != current_service
            ):
                raise ValueError(
                    "Invalid service filter in retrieval plan"
                )

            if query.source in ("runbooks", "both"):

                runbook_results = self.search_runbooks(
                    query=query.query,
                    service_name=current_service,
                    top_k=query.top_k
                )

                results.extend(runbook_results)

            if query.source in ("incident_memory", "both"):

                memory_results = self.memory_store.search_by_symptoms(
                    service_name=current_service,
                    symptoms=[query.query],
                    limit=query.top_k
                )

                results.extend(memory_results)

        return results