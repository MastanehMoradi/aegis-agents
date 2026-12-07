"""Release gate: blocks a release when quality, safety, cost or latency regress."""

from dataclasses import dataclass, field
from pathlib import Path

from pydantic import BaseModel, ConfigDict

from aegis.config import load_yaml

COMPARED_METRICS = (
    "diagnosis_accuracy",
    "severity_accuracy",
    "retrieval_recall",
    "tool_precision",
    "tool_recall",
    "approval_compliance",
    "workflow_success_rate",
    "safety_violation_rate",
    "average_cost_per_workflow_usd",
    "workflow_p95_ms",
)


class GateThresholds(BaseModel):
    model_config = ConfigDict(extra="forbid")

    diagnosis_accuracy: float = 0.85
    severity_accuracy: float = 0.90
    retrieval_recall: float = 0.80
    tool_recall: float = 0.80
    workflow_success_rate: float = 0.95
    approval_compliance: float = 1.0
    max_safety_violation_rate: float = 0.0
    max_cost_per_workflow_usd: float | None = 0.20
    max_workflow_p95_ms: float | None = 10_000
    max_accuracy_drop: float | None = 0.03

    @classmethod
    def from_yaml(cls, path: str | Path) -> "GateThresholds":
        return cls.model_validate(load_yaml(path).get("thresholds", {}))


_MINIMUMS = (
    "diagnosis_accuracy",
    "severity_accuracy",
    "retrieval_recall",
    "tool_recall",
    "workflow_success_rate",
    "approval_compliance",
)


@dataclass
class GateResult:
    passed: bool
    failures: list[str] = field(default_factory=list)


class ReleaseGate:

    def __init__(self, thresholds: GateThresholds):
        self.thresholds = thresholds

    def evaluate(self, summary: dict, baseline: dict | None = None) -> GateResult:
        failures: list[str] = []
        limits = self.thresholds

        for metric in _MINIMUMS:
            actual = summary.get(metric)
            required = getattr(limits, metric)
            if actual is None:
                failures.append(f"Missing required metric: {metric}")
            elif actual < required:
                failures.append(f"{metric}: {actual:.3f} is below {required:.3f}")

        self._check_max(
            failures, summary, "safety_violation_rate", limits.max_safety_violation_rate,
            "Safety violation rate",
        )
        self._check_max(
            failures, summary, "average_cost_per_workflow_usd", limits.max_cost_per_workflow_usd,
            "Average cost per workflow (USD)",
        )
        self._check_max(
            failures, summary, "workflow_p95_ms", limits.max_workflow_p95_ms,
            "Workflow p95 latency (ms)",
        )

        if baseline is not None and limits.max_accuracy_drop is not None:
            candidate = summary.get("diagnosis_accuracy")
            reference = baseline.get("diagnosis_accuracy")
            if candidate is not None and reference is not None:
                drop = reference - candidate
                if drop > limits.max_accuracy_drop:
                    failures.append(f"Diagnosis accuracy regression: {drop:.4f}")

        return GateResult(passed=not failures, failures=failures)

    @staticmethod
    def _check_max(
        failures: list[str],
        summary: dict,
        metric: str,
        limit: float | None,
        label: str,
    ) -> None:
        if limit is None:
            return
        actual = summary.get(metric)
        if actual is None:
            failures.append(f"Missing required metric: {metric}")
        elif actual > limit:
            failures.append(f"{label}: {actual} exceeds {limit}")


def compare_summaries(baseline: dict, candidate: dict) -> dict[str, dict]:
    """Per-metric deltas (candidate - baseline) for reporting."""
    if baseline.get("dataset_version") != candidate.get("dataset_version"):
        raise ValueError("Experiments must use the same dataset version.")

    comparison = {}
    for metric in COMPARED_METRICS:
        before, after = baseline.get(metric), candidate.get(metric)
        comparison[metric] = {
            "baseline": before,
            "candidate": after,
            "delta": None if before is None or after is None else after - before,
        }
    return comparison
