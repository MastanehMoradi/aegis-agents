from typing import Any

from openai import OpenAI

from src.aegis.rag.retrieval import (
    retrieve_candidates,
    rerank_candidates,
)


def create_runbook_search_service(
    client: OpenAI,
):
    def search_runbooks(
        query: str,
        service_name: str,
    ) -> dict[str, Any]:
        # 1. Retrieve candidates using hybrid search.
        candidates = retrieve_candidates(
            client=client,
            query=query,
            service=service_name,
            document_type="runbook",
            candidate_count=6,
        )

        # 2. Rerank candidates and keep the best three.
        ranked = rerank_candidates(
            query=query,
            candidates=candidates,
            top_k=3,
        )

        # 3. Return only the evidence needed by the LLM.
        results = []

        for item in ranked:
            results.append({
                "source": item["source"],
                "text": item["text"],
            })

        return {
            "query": query,
            "service_name": service_name,
            "results": results,
        }

    return search_runbooks