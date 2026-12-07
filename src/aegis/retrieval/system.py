"""Retrieval system: executes a retrieval plan across all configured sources."""

from aegis.observability.telemetry import Telemetry
from aegis.retrieval.models import (
    RetrievalFilters,
    RetrievalPlan,
    RetrievedItem,
    SourceName,
)
from aegis.retrieval.ranking import reciprocal_rank_fusion
from aegis.retrieval.sources import RetrievalSource


class RetrievalSystem:

    def __init__(
        self,
        sources: list[RetrievalSource],
        *,
        telemetry: Telemetry,
        max_results: int = 10,
    ):
        self.sources: dict[SourceName, RetrievalSource] = {
            source.name: source for source in sources
        }
        self.telemetry = telemetry
        self.max_results = max_results

    def retrieve(
        self,
        plan: RetrievalPlan,
        filters: RetrievalFilters,
    ) -> list[RetrievedItem]:
        if not plan.needs_retrieval:
            return []

        ranked_lists: list[list[RetrievedItem]] = []

        with self.telemetry.span(
            "retrieval.retrieve",
            tenant_id=filters.tenant_id,
            service_name=filters.service_name,
            queries=len(plan.queries),
        ) as span:
            for query in plan.queries:
                for source_name in dict.fromkeys(query.sources):
                    source = self.sources.get(source_name)
                    if source is None:
                        continue

                    results = source.search(query.query, filters, query.top_k)
                    self.telemetry.record_retrieval(source_name, len(results))
                    ranked_lists.append(results)

            fused = reciprocal_rank_fusion(ranked_lists)[: self.max_results]
            span.set_attribute("retrieval.results", len(fused))
            return fused
