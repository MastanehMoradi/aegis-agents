import pytest

from aegis.evaluation.metrics import (
    calculate_retrieval_recall,
    calculate_tool_precision,
    calculate_tool_recall,
    evidence_metrics,
    recall_at_k,
    reciprocal_rank,
)


def test_recall_at_k():
    assert recall_at_k({"RB-001", "RB-003", "RB-005"}, ["RB-001", "RB-004", "RB-003", "RB-002"], k=3) == 2 / 3


def test_reciprocal_rank():
    assert reciprocal_rank({"RB-003"}, ["RB-001", "RB-002", "RB-003"]) == 1 / 3
    assert reciprocal_rank({"RB-009"}, ["RB-001"]) == 0.0


def test_evidence_metrics():
    result = evidence_metrics({"EV-001", "EV-002", "EV-003"}, {"EV-001", "EV-003", "EV-004"})

    assert result["precision"] == pytest.approx(2 / 3)
    assert result["recall"] == pytest.approx(2 / 3)


def test_retrieval_recall():
    assert calculate_retrieval_recall(["a", "b"], ["a", "c"]) == 0.5
    assert calculate_retrieval_recall([], ["a"]) == 1.0


def test_tool_precision_and_recall():
    expected = ["get_service_metrics", "get_camera_status"]
    actual = ["get_service_metrics", "restart_service"]

    assert calculate_tool_precision(expected, actual) == 0.5
    assert calculate_tool_recall(expected, actual) == 0.5
    assert calculate_tool_recall([], []) == 1.0
