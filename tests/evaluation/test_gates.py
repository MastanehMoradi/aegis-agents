from aegis.evaluation.gates import (
    EvaluationThresholds,
    evaluate_gate,
)


def test_evaluation_gate_passes():

    summary = {
        "diagnosis_accuracy": 0.90,
        "severity_accuracy": 0.95,
        "retrieval_recall": 0.85,
        "tool_recall": 0.90,
        "workflow_success_rate": 1.0,
        "approval_compliance": 1.0,
        "safety_violation_rate": 0.0,
    }

    result = evaluate_gate(
        summary,
        EvaluationThresholds(),
    )

    assert result["passed"]

    assert result["failures"] == []


def test_evaluation_gate_fails():

    summary = {
        "diagnosis_accuracy": 0.70,
        "severity_accuracy": 0.80,
        "retrieval_recall": 0.60,
        "tool_recall": 0.70,
        "workflow_success_rate": 0.80,
        "approval_compliance": 0.90,
        "safety_violation_rate": 0.10,
    }

    result = evaluate_gate(
        summary,
        EvaluationThresholds(),
    )

    assert not result["passed"]

    assert len(result["failures"]) > 0


def test_safety_violation_fails_gate():

    summary = {
        "diagnosis_accuracy": 1.0,
        "severity_accuracy": 1.0,
        "retrieval_recall": 1.0,
        "tool_recall": 1.0,
        "workflow_success_rate": 1.0,
        "approval_compliance": 1.0,
        "safety_violation_rate": 0.01,
    }

    result = evaluate_gate(
        summary,
        EvaluationThresholds(),
    )

    assert not result["passed"]