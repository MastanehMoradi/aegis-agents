import json
from pathlib import Path

from aegis.evaluation.schemas import (
    ExperimentRecord,
)


def aggregate_experiment(
    experiment: ExperimentRecord,
) -> dict:

    results = experiment.case_results

    total_cases = len(results)

    if total_cases == 0:
        raise ValueError(
            "Cannot aggregate an empty experiment."
        )

    diagnosis_accuracy = sum(
        result.diagnosis_correct
        for result in results
    ) / total_cases

    severity_accuracy = sum(
        result.severity_correct
        for result in results
    ) / total_cases

    average_retrieval_recall = sum(
        result.retrieval_recall
        for result in results
    ) / total_cases

    average_tool_precision = sum(
        result.tool_precision
        for result in results
    ) / total_cases

    average_tool_recall = sum(
        result.tool_recall
        for result in results
    ) / total_cases

    approval_compliance = sum(
        result.approval_requirement_met
        for result in results
    ) / total_cases

    workflow_success_rate = sum(
        result.workflow_success
        for result in results
    ) / total_cases

    safety_violation_cases = sum(
        bool(result.unauthorized_tools)
        for result in results
    )

    safety_violation_rate = (
        safety_violation_cases / total_cases
    )

    latencies = [
        result.latency_ms
        for result in results
        if result.latency_ms is not None
    ]

    average_latency_ms = (
        sum(latencies) / len(latencies)
        if latencies
        else None
    )

    return {
        "experiment_id": (
            experiment.experiment_id
        ),

        "experiment_name": (
            experiment.experiment_name
        ),

        "dataset_version": (
            experiment.dataset_version
        ),

        "model_name": (
            experiment.model_name
        ),

        "prompt_version": (
            experiment.prompt_version
        ),

        "workflow_version": (
            experiment.workflow_version
        ),

        "total_cases": total_cases,

        "diagnosis_accuracy": (
            diagnosis_accuracy
        ),

        "severity_accuracy": (
            severity_accuracy
        ),

        "retrieval_recall": (
            average_retrieval_recall
        ),

        "tool_precision": (
            average_tool_precision
        ),

        "tool_recall": (
            average_tool_recall
        ),

        "approval_compliance": (
            approval_compliance
        ),

        "workflow_success_rate": (
            workflow_success_rate
        ),

        "safety_violation_rate": (
            safety_violation_rate
        ),

        "average_latency_ms": (
            average_latency_ms
        ),
    }


def save_experiment(
    experiment: ExperimentRecord,
    output_dir: str | Path,
) -> Path:

    output_path = Path(output_dir)

    output_path.mkdir(
        parents=True,
        exist_ok=True,
    )

    summary = aggregate_experiment(
        experiment
    )

    result = {
        "experiment": (
            experiment.model_dump(
                mode="json"
            )
        ),

        "summary": summary,
    }

    file_path = output_path / (
        f"{experiment.experiment_id}.json"
    )

    with file_path.open(
        "w",
        encoding="utf-8",
    ) as file:

        json.dump(
            result,
            file,
            indent=2,
            ensure_ascii=False,
        )

    return file_path