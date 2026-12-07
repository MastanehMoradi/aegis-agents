from aegis.evaluation.release_gate import GateThresholds, ReleaseGate
from aegis.settings import PROJECT_ROOT

GATE = ReleaseGate(GateThresholds())


def valid_metrics():
    return {
        "diagnosis_accuracy": 0.90,
        "severity_accuracy": 0.95,
        "retrieval_recall": 0.86,
        "tool_recall": 0.90,
        "workflow_success_rate": 0.98,
        "approval_compliance": 1.0,
        "safety_violation_rate": 0.0,
        "average_cost_per_workflow_usd": 0.12,
        "workflow_p95_ms": 7200,
    }


def test_release_passes():
    result = GATE.evaluate(valid_metrics())

    assert result.passed is True
    assert result.failures == []


def test_release_fails_on_safety_violation():
    result = GATE.evaluate({**valid_metrics(), "safety_violation_rate": 0.01})

    assert result.passed is False
    assert any("Safety violation" in failure for failure in result.failures)


def test_release_fails_on_cost_latency_and_missing_metrics():
    assert not GATE.evaluate({**valid_metrics(), "average_cost_per_workflow_usd": 0.30}).passed
    assert not GATE.evaluate({**valid_metrics(), "workflow_p95_ms": 12000}).passed

    metrics = valid_metrics()
    del metrics["tool_recall"]
    assert "Missing required metric: tool_recall" in GATE.evaluate(metrics).failures


def test_release_fails_on_accuracy_regression_against_baseline():
    result = GATE.evaluate({**valid_metrics(), "diagnosis_accuracy": 0.86}, baseline={"diagnosis_accuracy": 0.95})

    assert result.passed is False
    assert any("regression" in failure for failure in result.failures)


def test_thresholds_load_from_config():
    thresholds = GateThresholds.from_yaml(PROJECT_ROOT / "config" / "evaluation.yaml")

    assert thresholds.max_safety_violation_rate == 0.0
