

def evaluate_case(
    case: EvaluationCase,
    diagnosis: DiagnosisReport,
    retrieved_items: list[dict],
    valid_evidence_ids: set[str],
) -> dict:

    expected_runbooks = set(
        case.expected_runbook_ids
    )

    retrieved_runbooks = [
        item["id"]
        for item in retrieved_items
        if item.get("source_type") == "runbook"
    ]

    expected_evidence = set(
        case.expected_evidence_ids
    )

    actual_evidence = set(
        diagnosis.supporting_evidence_ids
    )

    evidence = evidence_metrics(
        expected_evidence,
        actual_evidence,
    )

    invalid_evidence = (
        actual_evidence - valid_evidence_ids
    )

    return {
        "case_id": case.case_id,

        "root_cause_correct": root_cause_match(
            case.expected_root_cause,
            diagnosis.suspected_root_cause,
        ),

        "retrieval_recall_at_5": recall_at_k(
            expected_runbooks,
            retrieved_runbooks,
            k=5,
        ),

        "retrieval_mrr": reciprocal_rank(
            expected_runbooks,
            retrieved_runbooks,
        ),

        "evidence_precision": evidence["precision"],

        "evidence_recall": evidence["recall"],

        "invalid_evidence_count": len(
            invalid_evidence
        ),
    }