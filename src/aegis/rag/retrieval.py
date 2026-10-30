
import json
import re

from typing import Any

from src.aegis.rag.knowledge import (
    INDEX_PATH,
    cosine_similarity,
    embed_texts,
)


def tokenize(text: str) -> set[str]:
    return set(re.findall(r"[a-z0-9_./-]+", text.lower()))


def keyword_score(query: str, text: str) -> float:
    query_terms = tokenize(query)
    document_terms = tokenize(text)

    if not query_terms:
        return 0.0

    # Baseline: proportion of query terms found in the passage.
    return len(query_terms & document_terms) / len(query_terms)


def load_index() -> list[dict[str, Any]]:
    return json.loads(INDEX_PATH.read_text(encoding="utf-8"))


def retrieve_candidates(
    client,
    query: str,
    service: str | None = None,
    document_type: str | None = None,
    candidate_count: int = 6,
) -> list[dict[str, Any]]:
    if not 1 <= candidate_count <= 100:
        raise ValueError("candidate_count must be between 1 and 100")

    chunks = load_index()

    # Apply eligibility filters before ranking.
    eligible = [
        chunk
        for chunk in chunks
        if (
            service is None
            or chunk["metadata"]["service"] in (service, "all")
        )
        and (
            document_type is None
            or chunk["metadata"]["document_type"] == document_type
        )
    ]

    if not eligible:
        return []

    query_vector = embed_texts(client, [query])[0]

    for chunk in eligible:
        chunk["semantic_score"] = cosine_similarity(
            query_vector,
            chunk["embedding"],
        )
        chunk["keyword_score"] = keyword_score(
            query,
            chunk["text"],
        )

    semantic_ranked = sorted(
        eligible,
        key=lambda item: item["semantic_score"],
        reverse=True,
    )

    keyword_ranked = sorted(
        eligible,
        key=lambda item: item["keyword_score"],
        reverse=True,
    )

    # Reciprocal Rank Fusion combines rankings without requiring
    # the two underlying scores to have the same scale.
    rrf_scores: dict[int, float] = {}
    k = 60

    for ranking in (semantic_ranked, keyword_ranked):
        for rank, chunk in enumerate(ranking, start=1):
            identity = id(chunk)
            rrf_scores[identity] = (
                rrf_scores.get(identity, 0.0)
                + 1.0 / (k + rank)
            )

    for chunk in eligible:
        chunk["hybrid_score"] = rrf_scores[id(chunk)]

    return sorted(
        eligible,
        key=lambda item: item["hybrid_score"],
        reverse=True,
    )[:candidate_count]


def rerank_candidates(
    query: str,
    candidates: list[dict[str, Any]],
    top_k: int = 3,
) -> list[dict[str, Any]]:
    if not 1 <= top_k <= 20:
        raise ValueError("top_k must be between 1 and 20")

    query_terms = tokenize(query)
    query_lower = query.lower()

    for chunk in candidates:
        text_lower = chunk["text"].lower()
        terms = tokenize(chunk["text"])

        coverage = (
            len(query_terms & terms) / len(query_terms)
            if query_terms
            else 0.0
        )

        exact_phrase = (
            1.0
            if query_lower in text_lower
            else 0.0
        )

        # A teaching baseline, not a calibrated probability.
        chunk["rerank_score"] = (
            0.65 * chunk["hybrid_score"]
            + 0.30 * coverage
            + 0.05 * exact_phrase
        )

    return sorted(
        candidates,
        key=lambda item: item["rerank_score"],
        reverse=True,
    )[:top_k]
