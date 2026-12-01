from collections.abc import Callable

from aegis.retrieval.models import RetrievalPlan


# RetrievalPlan
#     |
#     v
# Build search query + trusted metadata filters
#     |
#     +-----------------------+
#     |                       |
#     v                       v
# Vector search           BM25 search
#     |                       |
#     +-----------+-----------+
#                 |
#                 v
#         Reciprocal Rank Fusion
#                 |
#                 v
#         Deduplicate candidates
#                 |
#                 v
#           Cross-encoder
#             reranking
#                 |
#                 v
#         Top runbook results
#                 |
#                 +---- Historical memory search
#                 |
#                 v
#           Combined results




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
        current_service: str,
        tenant_id: str,
        environment: str,
    ) -> list[dict]:

        # 1. Build the search query from the retrieval plan.
        query = self.build_search_query(plan)

        # 2. Build trusted metadata filters.
        filters = {
            "tenant_id": tenant_id,
            "service_name": current_service,
            "environment": environment,
        }

        # 3. Retrieve candidates using vector search.
        vector_results = self.runbook_vector_search.search(
            query=query,
            filters=filters,
            top_k=20,
        )

        # 4. Retrieve candidates using BM25.
        keyword_results = self.bm25_search.search(
            query=query,
            filters=filters,
            top_k=20,
        )

        # 5. Combine rankings.
        hybrid_results = reciprocal_rank_fusion(
            ranked_lists=[
                vector_results,
                keyword_results,
            ]
        )

        # 6. Rerank the combined candidates.
        reranked_results = self.reranker.rerank(
            query=query,
            documents=hybrid_results,
            top_k=5,
        )

        # 7. Retrieve historical memories using
        #    your existing memory retrieval implementation.
        historical_memories = self.memory_store.search_by_symptoms(
            service_name=current_service,
            symptoms=plan.symptoms,
            limit=5,
        )

    # 8. Combine results.
        return [
            *reranked_results,
            *historical_memories,
        ]    
    
    # def execute(
    #     self,
    #     plan: RetrievalPlan,
    #     current_service: str
    # ):

    #     results = []

    #     for query in plan.queries:

    #         if (
    #             query.service_name is not None
    #             and query.service_name != current_service
    #         ):
    #             raise ValueError(
    #                 "Invalid service filter in retrieval plan"
    #             )

    #         if query.source in ("runbooks", "both"):

    #             runbook_results = self.search_runbooks(
    #                 query=query.query,
    #                 service_name=current_service,
    #                 top_k=query.top_k
    #             )

    #             results.extend(runbook_results)

    #         if query.source in ("incident_memory", "both"):

    #             memory_results = self.memory_store.search_by_symptoms(
    #                 service_name=current_service,
    #                 symptoms=[query.query],
    #                 limit=query.top_k
    #             )

    #             results.extend(memory_results)

    #     return results