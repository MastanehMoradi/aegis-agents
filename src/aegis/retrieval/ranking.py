

from collections import defaultdict
from typing import Any


def reciprocal_rank_fusion(
    ranked_lists: list[list[dict[str, Any]]],
    k: int = 60,
) -> list[dict[str, Any]]:

    scores: dict[str, float] = defaultdict(float)
    documents: dict[str, dict[str, Any]] = {}

    for ranked_list in ranked_lists:
        for rank, document in enumerate(ranked_list, start=1):

            document_id = document["id"]

            scores[document_id] += 1 / (k + rank)

            documents[document_id] = document

    results = []

    for document_id, score in scores.items():
        results.append({
            **documents[document_id],
            "rrf_score": score,
        })

    return sorted(
        results,
        key=lambda item: item["rrf_score"],
        reverse=True,
    )

