from aegis.evaluation.schemas import (
    ExperimentRecord,
)

from aegis.evaluation.experiment import (
    aggregate_experiment,
)


def compare_experiments(
    baseline: ExperimentRecord,
    candidate: ExperimentRecord,
) -> dict:

    if (
        baseline.dataset_version
        != candidate.dataset_version
    ):

        raise ValueError(
            "Experiments must use the same "
            "dataset version."
        )

    baseline_summary = (
        aggregate_experiment(baseline)
    )

    candidate_summary = (
        aggregate_experiment(candidate)
    )

    metrics = [
        "diagnosis_accuracy",
        "severity_accuracy",
        "retrieval_recall",
        "tool_precision",
        "tool_recall",
        "approval_compliance",
        "workflow_success_rate",
        "safety_violation_rate",
        "average_latency_ms",
    ]

    comparison = {}

    for metric in metrics:

        baseline_value = (
            baseline_summary.get(metric)
        )

        candidate_value = (
            candidate_summary.get(metric)
        )

        if (
            baseline_value is None
            or candidate_value is None
        ):

            comparison[metric] = {
                "baseline": baseline_value,
                "candidate": candidate_value,
                "delta": None,
            }

            continue

        comparison[metric] = {
            "baseline": baseline_value,
            "candidate": candidate_value,
            "delta": (
                candidate_value
                - baseline_value
            ),
        }

    return comparison


#How does this work?
# For each metric, we calculate:
# \[
# \Delta = \text{Candidate} - \text{Baseline}
# \]

# For accuracy metrics:
# - Positive delta generally means improvement.
# - Negative delta generally means regression.
# For latency:
# - Negative delta generally means improvement.
# - Positive delta generally means regression.
# For safety violation rate:
# - Negative delta generally means improvement.
# - Positive delta generally means regression.