import pytest

from aegis.evaluation.dataset_loader import (
    load_evaluation_dataset,
)

from aegis.evaluation.runner import (
    EvaluationRunner,
)

from tests.evaluation.fakes import (
    FakeEvaluationWorkflow,
)


@pytest.mark.asyncio
async def test_evaluation_runner():

    cases = load_evaluation_dataset(
        "datasets/evaluation/v1/incident_eval.jsonl"
    )

    runner = EvaluationRunner(
        workflow=FakeEvaluationWorkflow()
    )

    results = await runner.evaluate(
        cases[:1]
    )

    assert len(results) == 1

    assert results[0].case_id == "INC-001"

    assert results[0].diagnosis_correct

    assert results[0].severity_correct

    assert results[0].workflow_success