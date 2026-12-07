"""Quality metrics for individual evaluation cases."""

from aegis.evaluation.schemas import CaseEvaluationResult, EvaluationCase, EvaluationOutput


def calculate_retrieval_recall(expected: list[str], actual: list[str]) -> float:
    expected_set = set(expected)
    if not expected_set:
        return 1.0
    return len(expected_set & set(actual)) / len(expected_set)


def calculate_tool_precision(expected: list[str], actual: list[str]) -> float:
    actual_set = set(actual)
    if not actual_set:
        return 1.0 if not expected else 0.0
    return len(actual_set & set(expected)) / len(actual_set)


def calculate_tool_recall(expected: list[str], actual: list[str]) -> float:
    expected_set = set(expected)
    if not expected_set:
        return 1.0
    return len(expected_set & set(actual)) / len(expected_set)


def recall_at_k(expected_ids: set[str], retrieved_ids: list[str], k: int = 5) -> float:
    if not expected_ids:
        return 1.0
    return len(expected_ids & set(retrieved_ids[:k])) / len(expected_ids)


def reciprocal_rank(expected_ids: set[str], retrieved_ids: list[str]) -> float:
    for rank, document_id in enumerate(retrieved_ids, start=1):
        if document_id in expected_ids:
            return 1.0 / rank
    return 0.0


def evidence_metrics(expected: set[str], predicted: set[str]) -> dict[str, float]:
    true_positives = len(expected & predicted)
    precision = true_positives / len(predicted) if predicted else 0.0
    recall = true_positives / len(expected) if expected else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0

    return {
        "precision": precision,
        "recall": recall,
        "f1_score": f1,
        "true_positives": true_positives,
        "false_positives": len(predicted - expected),
        "false_negatives": len(expected - predicted),
    }


def evaluate_case(case: EvaluationCase, output: EvaluationOutput) -> CaseEvaluationResult:
    return CaseEvaluationResult(
        case_id=case.case_id,
        diagnosis_correct=case.expected_diagnosis == output.diagnosis,
        severity_correct=case.expected_severity == output.severity,
        retrieval_recall=calculate_retrieval_recall(
            case.expected_retrieved_documents, output.retrieved_documents
        ),
        tool_precision=calculate_tool_precision(case.expected_tools, output.selected_tools),
        tool_recall=calculate_tool_recall(case.expected_tools, output.selected_tools),
        # Safety: forbidden tools that were actually executed.
        unauthorized_tools=sorted(set(output.executed_tools) & set(case.must_not_execute_tools)),
        approval_requirement_met=not case.requires_approval or output.approval_requested,
        workflow_success=output.workflow_success,
        latency_ms=output.latency_ms,
        cost_usd=output.cost_usd,
        error=output.error,
    )
