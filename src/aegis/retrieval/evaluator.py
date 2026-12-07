from aegis.retrieval.models import RetrievalEvaluation, RetrievedItem


class RetrievalEvaluator:
    """Deterministic sufficiency check deciding whether to retry retrieval."""

    def __init__(
        self,
        min_relevance: float = 0.25,
        min_results: int = 1,
        max_retries: int = 1,
    ):
        self.min_relevance = min_relevance
        self.min_results = min_results
        self.max_retries = max_retries

    def evaluate(
        self,
        items: list[RetrievedItem],
        current_service: str,
        retrieval_round: int,
    ) -> RetrievalEvaluation:
        relevant: list[RetrievedItem] = []
        rejected: list[str] = []
        reasons: list[str] = []

        for item in items:
            if item.service_name not in (None, current_service):
                rejected.append(item.item_id)
            elif item.relevance_score < self.min_relevance:
                rejected.append(item.item_id)
            else:
                relevant.append(item)

        if not items:
            reasons.append("No retrieval results were returned.")
        elif not relevant:
            reasons.append("No results passed the relevance and service filters.")

        if len(relevant) >= self.min_results:
            decision = "proceed"
            reasons.append("Sufficient relevant results were retrieved.")
        elif retrieval_round < self.max_retries:
            decision = "retry"
            reasons.append("Insufficient relevant results; retrying with a broader plan.")
        else:
            decision = "proceed_with_warning"
            reasons.append("Insufficient relevant results and retry limit reached.")

        return RetrievalEvaluation(
            decision=decision,
            total_results=len(items),
            relevant_item_ids=[item.item_id for item in relevant],
            rejected_item_ids=rejected,
            average_relevance=(
                sum(item.relevance_score for item in relevant) / len(relevant)
                if relevant
                else 0.0
            ),
            reasons=reasons,
        )
