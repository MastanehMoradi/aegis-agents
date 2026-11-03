from aegis.retrieval.models import RetrievedItem

# a deterministic evaluator based on relevance score and count of relevant items
# Later, you can introduce an LLM-based evaluator or a cross-encoder reranker
# class RetrievalEvaluator:

#     def evaluate(
#         self,
#         results: list[RetrievedItem]
#     ) -> dict:

#         if not results:
#             return {
#                 "sufficient": False,
#                 "reason": "No relevant information retrieved"
#             }

#         relevant = [
#             item for item in results
#             if item.relevance_score >= 0.70
#         ]

#         return {
#             "sufficient": len(relevant) >= 2,
#             "reason": (
#                 "Enough relevant information retrieved"
#                 if len(relevant) >= 2
#                 else "More targeted retrieval is needed"
#             )
#         }



from typing import Any, Literal

from pydantic import BaseModel, Field


class RetrievalEvaluation(BaseModel):
    decision: Literal["proceed", "retry", "proceed_with_warning"]

    total_results: int = 0
    relevant_results: int = 0

    relevant_item_ids: list[str] = Field(default_factory=list)
    rejected_item_ids: list[str] = Field(default_factory=list)

    average_relevance: float = Field(default=0.0, ge=0, le=1)

    reasons: list[str] = Field(default_factory=list)


class RetrievalEvaluator:

    def __init__(
        self,
        min_relevance: float = 0.60,
        min_results: int = 1,
        max_retries: int = 1,
    ):
        self.min_relevance = min_relevance
        self.min_results = min_results
        self.max_retries = max_retries

    def evaluate(
        self,
        retrieved_items: list[dict[str, Any]],
        current_service: str,
        retrieval_round: int,
    ) -> RetrievalEvaluation:

        relevant = []
        rejected = []
        reasons = []

        for item in retrieved_items:

            item_id = item.get("item_id", "unknown")
            service_name = item.get("service_name")

            try:
                score = float(item.get("relevance_score", 0))
            except (TypeError, ValueError):
                score = 0.0

            # Reject results from another service.
            if service_name != current_service:
                rejected.append(item_id)
                continue

            # Reject results below the relevance threshold.
            if not 0 <= score <= 1 or score < self.min_relevance:
                rejected.append(item_id)
                continue

            relevant.append(item)

        average_score = (
            sum(float(item["relevance_score"]) for item in relevant)
            / len(relevant)
            if relevant else 0.0
        )

        if not retrieved_items:
            reasons.append("No retrieval results were returned.")

        if retrieved_items and not relevant:
            reasons.append(
                "No results passed the relevance and service filters."
            )

        if len(relevant) < self.min_results:

            if retrieval_round < self.max_retries:
                decision = "retry"
                reasons.append(
                    "Insufficient relevant results. "
                    "Another retrieval attempt is allowed."
                )
            else:
                decision = "proceed_with_warning"
                reasons.append(
                    "Insufficient relevant results and retry limit reached."
                )

        else:
            decision = "proceed"
            reasons.append(
                "Sufficient relevant results were retrieved."
            )

        return RetrievalEvaluation(
            decision=decision,
            total_results=len(retrieved_items),
            relevant_results=len(relevant),
            relevant_item_ids=[
                item.get("item_id", "unknown")
                for item in relevant
            ],
            rejected_item_ids=rejected,
            average_relevance=average_score,
            reasons=reasons,
        )