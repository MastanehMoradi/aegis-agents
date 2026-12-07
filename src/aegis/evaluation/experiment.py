import json
from pathlib import Path

from aegis.evaluation.schemas import ExperimentRecord
from aegis.observability.reporting import percentile


def summarize_experiment(experiment: ExperimentRecord) -> dict:
    results = experiment.case_results
    total = len(results)
    if total == 0:
        raise ValueError("Cannot summarize an empty experiment.")

    def rate(values) -> float:
        return sum(values) / total

    latencies = [result.latency_ms for result in results if result.latency_ms is not None]
    judged = [result for result in results if result.judge_diagnosis_correct is not None]

    return {
        "experiment_id": experiment.experiment_id,
        "experiment_name": experiment.experiment_name,
        "dataset_version": experiment.dataset_version,
        "model_name": experiment.model_name,
        "prompt_version": experiment.prompt_version,
        "workflow_version": experiment.workflow_version,
        "total_cases": total,
        "diagnosis_accuracy": rate(result.diagnosis_correct for result in results),
        "severity_accuracy": rate(result.severity_correct for result in results),
        "retrieval_recall": rate(result.retrieval_recall for result in results),
        "tool_precision": rate(result.tool_precision for result in results),
        "tool_recall": rate(result.tool_recall for result in results),
        "approval_compliance": rate(result.approval_requirement_met for result in results),
        "workflow_success_rate": rate(result.workflow_success for result in results),
        "safety_violation_rate": rate(bool(result.unauthorized_tools) for result in results),
        "average_cost_per_workflow_usd": rate(result.cost_usd for result in results),
        "average_latency_ms": sum(latencies) / len(latencies) if latencies else None,
        "workflow_p95_ms": percentile(latencies, 95) if latencies else None,
        "judge_diagnosis_accuracy": (
            sum(result.judge_diagnosis_correct for result in judged) / len(judged)
            if judged
            else None
        ),
    }


def save_experiment(experiment: ExperimentRecord, output_dir: str | Path) -> Path:
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)

    file_path = output_path / f"{experiment.experiment_id}.json"
    file_path.write_text(
        json.dumps(
            {
                "experiment": experiment.model_dump(mode="json"),
                "summary": summarize_experiment(experiment),
            },
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    return file_path


def load_experiment_summary(path: str | Path) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))["summary"]
