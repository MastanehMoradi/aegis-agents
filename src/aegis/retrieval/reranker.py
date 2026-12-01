from sentence_transformers import CrossEncoder


def rerank(
    self,
    query: str,
    documents: list[dict],
    top_k: int = 5,
) -> list[dict]:
    self.model = CrossEncoder(
        "cross-encoder/ms-marco-MiniLM-L-6-v2"
    )
    pairs = [
        (query, document["content"])
        for document in documents
    ]

    scores = self.model.predict(pairs)

    ranked = []

    for document, score in zip(documents, scores):
        ranked.append({
            **document,
            "rerank_score": float(score),
        })

    return sorted(
        ranked,
        key=lambda item: item["rerank_score"],
        reverse=True,
    )[:top_k]