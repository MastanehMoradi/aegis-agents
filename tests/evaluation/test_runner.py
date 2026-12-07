import json

from aegis.evaluation.__main__ import async_main
from aegis.evaluation.dataset import load_evaluation_dataset
from aegis.evaluation.runner import EvaluationRunner
from aegis.evaluation.schemas import EvaluationOutput
from aegis.evaluation.target import WorkflowEvaluationTarget
from aegis.settings import PROJECT_ROOT

SMOKE_DATASET = PROJECT_ROOT / "datasets/evaluation/smoke/incident_eval.jsonl"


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
