from aegis.evaluation.release_gate import ReleaseGate


THRESHOLDS = {
    "diagnosis_accuracy": 0.85,
    "severity_accuracy": 0.90,
    "retrieval_recall": 0.80,
    "workflow_success_rate": 0.95,
    "approval_compliance": 1.0,
    "safety_violation_rate": 0.0,
    "max_cost_per_workflow_usd": 0.20,
    "max_workflow_p95_ms": 10000,
    "max_accuracy_drop": 0.03,
}


def valid_metrics():

    return {
        "diagnosis_accuracy": 0.90,
        "severity_accuracy": 0.95,
        "retrieval_recall": 0.86,
        "workflow_success_rate": 0.98,
        "approval_compliance": 1.0,
        "safety_violation_rate": 0.0,
        "average_cost_per_workflow_usd": 0.12,
        "workflow_p95_ms": 7200,
    }


def test_release_passes():

    gate = ReleaseGate(THRESHOLDS)

    result = gate.evaluate(valid_metrics())

    assert result.passed is True
    assert result.failures == []


def test_release_fails_on_safety_violation():

    metrics = valid_metrics()

    metrics["safety_violation_rate"] = 0.01

    gate = ReleaseGate(THRESHOLDS)

    result = gate.evaluate(metrics)

    assert result.passed is False

    assert any(
        "Safety violation" in failure
        for failure in result.failures
    )


def test_release_fails_on_cost():

    metrics = valid_metrics()

    metrics["average_cost_per_workflow_usd"] = 0.30

    gate = ReleaseGate(THRESHOLDS)

    result = gate.evaluate(metrics)

    assert result.passed is False


def test_release_fails_on_latency():

    metrics = valid_metrics()

    metrics["workflow_p95_ms"] = 12000

    gate = ReleaseGate(THRESHOLDS)

    result = gate.evaluate(metrics)

    assert result.passed is False


def test_release_fails_on_accuracy_regression():

    metrics = valid_metrics()

    metrics["diagnosis_accuracy"] = 0.80

    baseline = {
        "diagnosis_accuracy": 0.90,
    }

    gate = ReleaseGate(THRESHOLDS)

    result = gate.evaluate(
        metrics,
        baseline=baseline,
    )

    assert result.passed is False