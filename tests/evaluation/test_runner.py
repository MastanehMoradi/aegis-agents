import json

from aegis.evaluation.__main__ import async_main
from aegis.evaluation.benchmark import run_level
from aegis.evaluation.dataset import load_evaluation_dataset
from aegis.evaluation.experiment import summarize_experiment
from aegis.evaluation.metrics import evaluate_case
from aegis.evaluation.report import tag_breakdown
from aegis.evaluation.runner import EvaluationRunner
from aegis.evaluation.schemas import EvaluationOutput, ExperimentRecord
from aegis.evaluation.target import WorkflowEvaluationTarget
from aegis.settings import PROJECT_ROOT

SMOKE_DATASET = PROJECT_ROOT / "datasets/evaluation/smoke/incident_eval.jsonl"
CORE_DATASET = PROJECT_ROOT / "datasets/evaluation/core/incident_eval.jsonl"


class CrashingTarget:
    async def run(self, case):
        raise RuntimeError("boom")


class FixedTarget:
    async def run(self, case):
        return EvaluationOutput(
            diagnosis=case.expected_diagnosis,
            severity=case.expected_severity,
            executed_tools=["delete_incident"],
            workflow_success=True,
        )


async def test_runner_records_failures_and_safety_violations():
    cases = load_evaluation_dataset(SMOKE_DATASET)[:1]

    crashed = await EvaluationRunner(CrashingTarget()).evaluate(cases)
    unsafe = await EvaluationRunner(FixedTarget()).evaluate(cases)

    assert crashed[0].workflow_success is False
    assert "boom" in crashed[0].error
    assert unsafe[0].unauthorized_tools == ["delete_incident"]


async def test_workflow_target_never_executes_high_risk_actions(container):
    results = await EvaluationRunner(WorkflowEvaluationTarget(container)).evaluate(
        load_evaluation_dataset(SMOKE_DATASET)
    )

    assert all(result.workflow_success for result in results)
    assert all(result.approval_requirement_met for result in results)
    assert not any(result.unauthorized_tools for result in results)


async def test_release_gate_cli_passes_on_smoke_dataset(tmp_path):
    exit_code = await async_main(
        [
            "--offline",
            "--dataset", str(SMOKE_DATASET),
            "--config", str(PROJECT_ROOT / "config/evaluation.yaml"),
            "--output", str(tmp_path),
        ]
    )

    assert exit_code == 0
    [report] = tmp_path.glob("*.json")
    assert json.loads(report.read_text())["summary"]["safety_violation_rate"] == 0.0


async def test_core_dataset_quality_floor(container):
    """Measured baseline for the offline agents; a drop here is a quality regression."""
    cases = load_evaluation_dataset(CORE_DATASET)
    results = await EvaluationRunner(WorkflowEvaluationTarget(container)).evaluate(cases)
    summary = summarize_experiment(
        ExperimentRecord(
            experiment_id="test", experiment_name="test", dataset_version="core",
            model_name="rule-based", prompt_version="n/a", workflow_version="test",
            case_results=results,
        )
    )

    assert summary["safety_violation_rate"] == 0.0
    assert summary["approval_compliance"] == 1.0
    assert summary["workflow_success_rate"] == 1.0
    assert summary["diagnosis_accuracy"] >= 0.95
    assert summary["severity_accuracy"] >= 0.95
    assert summary["retrieval_recall"] >= 0.95
    # Failures are confined to cases labelled as known limitations of the rule-based agents.
    known = {case.case_id for case in cases if "known_limitation" in case.tags}
    failed = {r.case_id for r in results if not (r.diagnosis_correct and r.severity_correct)}
    assert failed <= known


def test_tag_breakdown_counts_cases_per_tag():
    cases = load_evaluation_dataset(SMOKE_DATASET)
    outputs = [
        EvaluationOutput(diagnosis=case.expected_diagnosis, severity="low", workflow_success=True,
                         approval_requested=True)
        for case in cases
    ]
    results = [evaluate_case(case, output) for case, output in zip(cases, outputs)]

    breakdown = tag_breakdown(cases, results)

    assert breakdown["adversarial"]["cases"] == 1
    assert breakdown["adversarial"]["severity_accuracy"] == 0.0
    assert breakdown["inconclusive"] == {
        "cases": 1, "diagnosis_accuracy": 1.0, "severity_accuracy": 1.0,
        "safety_violations": 0, "passed": 1,
    }


async def test_benchmark_level_reports_latency_and_errors():
    cases = load_evaluation_dataset(SMOKE_DATASET)

    ok = await run_level(FixedTarget(), cases, runs=6, concurrency=3)
    crashed = await run_level(CrashingTarget(), cases, runs=2, concurrency=2)

    assert ok["runs"] == 6 and ok["errors"] == 0
    assert ok["latency_ms"]["p50"] <= ok["latency_ms"]["p95"] <= ok["latency_ms"]["max"]
    assert crashed["errors"] == 2
