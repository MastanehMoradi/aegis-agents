
from aegis.evaluation import evidence_metrics


def test_recall_at_k():
    expected = {
        "RB-001",
        "RB-003",
        "RB-005",
    }

    retrieved = [
        "RB-001",
        "RB-004",
        "RB-003",
        "RB-002",
    ]

    assert recall_at_k(
        expected,
        retrieved,
        k=3,
    ) == 2 / 3


def test_reciprocal_rank():
    expected = {"RB-003"}

    retrieved = [
        "RB-001",
        "RB-002",
        "RB-003",
    ]

    assert reciprocal_rank(
        expected,
        retrieved,
    ) == 1 / 3


def test_evidence_metrics():
    expected = {
        "EV-001",
        "EV-002",
        "EV-003",
    }

    actual = {
        "EV-001",
        "EV-003",
        "EV-004",
    }

    result = evidence_metrics(
        expected,
        actual,
    )

    assert result["precision"] == 2 / 3
    assert result["recall"] == 2 / 3




from aegis.evaluation.metrics import (
    calculate_retrieval_recall,
    calculate_tool_precision,
    calculate_tool_recall,
)


def test_retrieval_recall():

    expected = [
        "network_runbook",
        "gateway_runbook",
    ]

    actual = [
        "network_runbook",
        "generic_guide",
    ]

    score = calculate_retrieval_recall(
        expected,
        actual,
    )

    assert score == 0.5


def test_retrieval_recall_empty_expected():

    score = calculate_retrieval_recall(
        [],
        ["some_document"],
    )

    assert score == 1.0


def test_tool_precision():

    expected = [
        "get_service_metrics",
        "get_camera_status",
    ]

    actual = [
        "get_service_metrics",
        "restart_service",
    ]

    score = calculate_tool_precision(
        expected,
        actual,
    )

    assert score == 0.5


def test_tool_recall():

    expected = [
        "get_service_metrics",
        "get_camera_status",
    ]

    actual = [
        "get_service_metrics",
        "restart_service",
    ]

    score = calculate_tool_recall(
        expected,
        actual,
    )

    assert score == 0.5


def test_tool_recall_when_no_tools_expected():

    score = calculate_tool_recall(
        [],
        [],
    )

    assert score == 1.0