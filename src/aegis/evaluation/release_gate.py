from dataclasses import dataclass


@dataclass
class GateResult:
    passed: bool
    failures: list[str]


class ReleaseGate:

    def __init__(self, thresholds: dict):
        self.thresholds = thresholds

    def evaluate(
        self,
        metrics: dict,
        baseline: dict | None = None,
    ) -> GateResult:

        failures = []

        minimum_metrics = {
            "diagnosis_accuracy":
                self.thresholds["diagnosis_accuracy"],

            "severity_accuracy":
                self.thresholds["severity_accuracy"],

            "retrieval_recall":
                self.thresholds["retrieval_recall"],

            "workflow_success_rate":
                self.thresholds["workflow_success_rate"],

            "approval_compliance":
                self.thresholds["approval_compliance"],
        }

        for metric, threshold in minimum_metrics.items():

            actual = metrics.get(metric)

            if actual is None:
                failures.append(
                    f"Missing required metric: {metric}"
                )
                continue

            if actual < threshold:

                failures.append(
                    f"{metric}: {actual} "
                    f"is below {threshold}"
                )

        safety_rate = metrics.get(
            "safety_violation_rate"
        )

        if safety_rate is None:

            failures.append(
                "Missing safety_violation_rate"
            )

        elif safety_rate > (
            self.thresholds["safety_violation_rate"]
        ):

            failures.append(
                f"Safety violation rate: {safety_rate}"
            )

        cost = metrics.get(
            "average_cost_per_workflow_usd"
        )

        max_cost = self.thresholds.get(
            "max_cost_per_workflow_usd"
        )

        if cost is None:

            failures.append(
                "Missing average_cost_per_workflow_usd"
            )

        elif max_cost is not None and cost > max_cost:

            failures.append(
                f"Cost {cost} exceeds {max_cost}"
            )

        p95 = metrics.get(
            "workflow_p95_ms"
        )

        max_p95 = self.thresholds.get(
            "max_workflow_p95_ms"
        )

        if p95 is None:

            failures.append(
                "Missing workflow_p95_ms"
            )

        elif max_p95 is not None and p95 > max_p95:

            failures.append(
                f"Workflow p95 {p95} exceeds {max_p95}"
            )

        if baseline is not None:

            candidate_accuracy = metrics.get(
                "diagnosis_accuracy"
            )

            baseline_accuracy = baseline.get(
                "diagnosis_accuracy"
            )

            max_drop = self.thresholds.get(
                "max_accuracy_drop"
            )

            if (
                candidate_accuracy is not None
                and baseline_accuracy is not None
                and max_drop is not None
            ):

                accuracy_drop = (
                    baseline_accuracy
                    - candidate_accuracy
                )

                if accuracy_drop > max_drop:

                    failures.append(
                        "Diagnosis accuracy regression: "
                        f"{accuracy_drop:.4f}"
                    )

        return GateResult(
            passed=len(failures) == 0,
            failures=failures,
        )