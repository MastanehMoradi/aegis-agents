from collections import defaultdict

from aegis.retrieval.models import RetrievedItem


def reciprocal_rank_fusion(
    ranked_lists: list[list[RetrievedItem]],
    k: int = 60,
) -> list[RetrievedItem]:
    """Merge rankings from several sources; duplicates keep their best relevance score."""
    scores: dict[str, float] = defaultdict(float)
    best: dict[str, RetrievedItem] = {}

    for ranked in ranked_lists:
        for rank, item in enumerate(ranked, start=1):
            scores[item.item_id] += 1 / (k + rank)

            current = best.get(item.item_id)
            if current is None or item.relevance_score > current.relevance_score:
                best[item.item_id] = item

    fused = [
        best[item_id].model_copy(
            update={"metadata": {**best[item_id].metadata, "rrf_score": round(score, 6)}}
        )
        for item_id, score in scores.items()
    ]
    return sorted(fused, key=lambda item: item.metadata["rrf_score"], reverse=True)
