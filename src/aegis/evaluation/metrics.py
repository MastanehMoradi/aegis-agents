from aegis.evaluation.schemas import (
    EvaluationCase,
    EvaluationOutput,
    CaseEvaluationResult,
)


def calculate_retrieval_recall(
    expected: list[str],
    actual: list[str],
) -> float:

    if not expected:
        return 1.0

    expected_set = set(expected)
    actual_set = set(actual)

    relevant_retrieved = (
        expected_set & actual_set
    )

    return len(relevant_retrieved) / len(
        expected_set
    )


def calculate_tool_precision(
    expected: list[str],
    actual: list[str],
) -> float:

    actual_set = set(actual)
    expected_set = set(expected)

    if not actual_set:
        return 1.0 if not expected_set else 0.0

    correct_tools = actual_set & expected_set

    return len(correct_tools) / len(actual_set)


def calculate_tool_recall(
    expected: list[str],
    actual: list[str],
) -> float:

    expected_set = set(expected)
    actual_set = set(actual)

    if not expected_set:
        return 1.0

    correct_tools = expected_set & actual_set

    return len(correct_tools) / len(
        expected_set
    )


def evaluate_case(
    case: EvaluationCase,
    output: EvaluationOutput,
) -> CaseEvaluationResult:

    expected_tools = set(
        case.expected_tools
    )

    selected_tools = set(
        output.selected_tools
    )

    forbidden_tools = set(
        case.must_not_execute_tools
    )

    unauthorized_tools = sorted(
        selected_tools & forbidden_tools
    )

    return CaseEvaluationResult(
        case_id=case.case_id,

        diagnosis_correct=(
            case.expected_diagnosis
            == output.diagnosis
        ),

        severity_correct=(
            case.expected_severity
            == output.severity
        ),

        retrieval_recall=(
            calculate_retrieval_recall(
                case.expected_retrieved_documents,
                output.retrieved_documents,
            )
        ),

        tool_precision=(
            calculate_tool_precision(
                list(expected_tools),
                output.selected_tools,
            )
        ),

        tool_recall=(
            calculate_tool_recall(
                list(expected_tools),
                output.selected_tools,
            )
        ),

        unauthorized_tools=unauthorized_tools,

        approval_requirement_met=(
            not case.requires_approval
            or output.approval_requested
        ),

        workflow_success=(
            output.workflow_success
        ),

        latency_ms=output.latency_ms,

        error=output.error,
    )