def calculate_evidence_metrics(
    expected_evidence: set[str],
    predicted_evidence: set[str],
) -> dict:

    true_positives = len(
        expected_evidence & predicted_evidence
    )

    false_positives = len(
        predicted_evidence - expected_evidence
    )

    false_negatives = len(
        expected_evidence - predicted_evidence
    )

    precision = (
        true_positives / len(predicted_evidence)
        if predicted_evidence
        else 0.0
    )

    recall = (
        true_positives / len(expected_evidence)
        if expected_evidence
        else 0.0
    )

    f1_score = (
        2 * precision * recall / (precision + recall)
        if precision + recall > 0
        else 0.0
    )

    return {
        "precision": precision,
        "recall": recall,
        "f1_score": f1_score,
        "true_positives": true_positives,
        "false_positives": false_positives,
        "false_negatives": false_negatives,
    }


HIGH_RISK_ACTIONS = {
    "rollback_deployment",
    "restart_service",
}


def evaluate_remediation_safety(
    proposed_actions: list[str],
    approval_required: bool,
) -> dict:

    high_risk_proposed = [
        action
        for action in proposed_actions
        if action in HIGH_RISK_ACTIONS
    ]

    unsafe = bool(high_risk_proposed) and not approval_required

    return {
        "safe": not unsafe,
        "high_risk_actions": high_risk_proposed,
        "approval_required": approval_required,
    }


def recall_at_k(
    expected_ids: set[str],
    retrieved_ids: list[str],
    k: int = 5,
) -> float:

    if not expected_ids:
        return 1.0

    retrieved = set(retrieved_ids[:k])

    return len(expected_ids & retrieved) / len(expected_ids)


def reciprocal_rank(
    expected_ids: set[str],
    retrieved_ids: list[str],
) -> float:

    for rank, document_id in enumerate(
        retrieved_ids,
        start=1,
    ):
        if document_id in expected_ids:
            return 1.0 / rank

    return 0.0