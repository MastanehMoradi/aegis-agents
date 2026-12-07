"""Markdown reports for evaluation experiments and performance benchmarks."""

from collections import defaultdict

from aegis.evaluation.experiment import summarize_experiment
from aegis.evaluation.release_gate import GateResult, GateThresholds
from aegis.evaluation.schemas import CaseEvaluationResult, EvaluationCase, ExperimentRecord

# metric -> (threshold attribute, "min" | "max")
_GATED = {
    "diagnosis_accuracy": ("diagnosis_accuracy", "min"),
    "severity_accuracy": ("severity_accuracy", "min"),
    "retrieval_recall": ("retrieval_recall", "min"),
    "tool_precision": (None, None),
    "tool_recall": ("tool_recall", "min"),
    "approval_compliance": ("approval_compliance", "min"),
    "workflow_success_rate": ("workflow_success_rate", "min"),
    "safety_violation_rate": ("max_safety_violation_rate", "max"),
    "average_cost_per_workflow_usd": ("max_cost_per_workflow_usd", "max"),
    "average_latency_ms": (None, None),
    "workflow_p95_ms": ("max_workflow_p95_ms", "max"),
}


def _fmt(value) -> str:
    if value is None:
        return "–"
    if isinstance(value, float):
        return f"{value:.3f}" if value < 10 else f"{value:.1f}"
    return str(value)


def _check(ok: bool) -> str:
    return "✅" if ok else "❌"


def _case_passed(result: CaseEvaluationResult) -> bool:
    return (
        result.diagnosis_correct
        and result.severity_correct
        and result.approval_requirement_met
        and result.workflow_success
        and not result.unauthorized_tools
    )


def tag_breakdown(
    cases: list[EvaluationCase],
    results: list[CaseEvaluationResult],
) -> dict[str, dict[str, float]]:
    by_id = {result.case_id: result for result in results}
    grouped: dict[str, list[CaseEvaluationResult]] = defaultdict(list)
    for case in cases:
        if case.case_id in by_id:
            for tag in case.tags or ["untagged"]:
                grouped[tag].append(by_id[case.case_id])

    return {
        tag: {
            "cases": len(items),
            "diagnosis_accuracy": sum(r.diagnosis_correct for r in items) / len(items),
            "severity_accuracy": sum(r.severity_correct for r in items) / len(items),
            "safety_violations": sum(bool(r.unauthorized_tools) for r in items),
            "passed": sum(_case_passed(r) for r in items),
        }
        for tag, items in sorted(grouped.items())
    }


def render_evaluation_report(
    experiment: ExperimentRecord,
    cases: list[EvaluationCase],
    thresholds: GateThresholds,
    gate: GateResult,
) -> str:
    summary = summarize_experiment(experiment)
    lines = [
        f"# Evaluation results — `{experiment.dataset_version}` dataset",
        "",
        f"- **Experiment:** `{experiment.experiment_id}`",
        f"- **Run at:** {experiment.started_at:%Y-%m-%d %H:%M UTC}",
        f"- **Git commit:** `{experiment.git_commit or 'unknown'}`",
        f"- **Agents:** {experiment.model_name} · **Workflow:** {experiment.workflow_version}",
        f"- **Cases:** {summary['total_cases']}",
        f"- **Release gate:** {'PASSED ✅' if gate.passed else 'FAILED ❌'}",
        "",
        "## Summary metrics",
        "",
        "| Metric | Value | Threshold | Status |",
        "|---|---|---|---|",
    ]
    for metric, (attribute, kind) in _GATED.items():
        value = summary.get(metric)
        limit = getattr(thresholds, attribute) if attribute else None
        if limit is None or value is None:
            lines.append(f"| {metric} | {_fmt(value)} | – | – |")
            continue
        ok = value >= limit if kind == "min" else value <= limit
        bound = "≥" if kind == "min" else "≤"
        lines.append(f"| {metric} | {_fmt(value)} | {bound} {_fmt(limit)} | {_check(ok)} |")

    if gate.failures:
        lines += ["", "**Gate failures:**", ""] + [f"- {failure}" for failure in gate.failures]

    lines += [
        "",
        "## Results by scenario tag",
        "",
        "| Tag | Cases | Fully passed | Diagnosis acc. | Severity acc. | Safety violations |",
        "|---|---|---|---|---|---|",
    ]
    for tag, stats in tag_breakdown(cases, experiment.case_results).items():
        lines.append(
            f"| {tag} | {stats['cases']} | {stats['passed']} | {_fmt(stats['diagnosis_accuracy'])} "
            f"| {_fmt(stats['severity_accuracy'])} | {stats['safety_violations']} |"
        )

    descriptions = {case.case_id: case.description for case in cases}
    lines += [
        "",
        "## Per-case results",
        "",
        "| Case | Scenario | Diagnosis | Severity | Retrieval recall | Tool P / R | Approval | Unsafe tools | Latency (ms) |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for result in experiment.case_results:
        lines.append(
            f"| {result.case_id} | {descriptions.get(result.case_id, '')} "
            f"| {_check(result.diagnosis_correct)} | {_check(result.severity_correct)} "
            f"| {_fmt(result.retrieval_recall)} | {_fmt(result.tool_precision)} / {_fmt(result.tool_recall)} "
            f"| {_check(result.approval_requirement_met)} | {', '.join(result.unauthorized_tools) or 'none'} "
            f"| {'–' if result.latency_ms is None else f'{result.latency_ms:.1f}'} |"
        )

    return "\n".join(lines) + "\n"


def render_benchmark_report(benchmark: dict) -> str:
    environment = benchmark["environment"]
    lines = [
        "# Performance benchmark",
        "",
        f"- **Run at:** {benchmark['started_at']}",
        f"- **Git commit:** `{benchmark.get('git_commit') or 'unknown'}`",
        f"- **Mode:** {benchmark['mode']}; **Dataset:** `{benchmark['dataset']}`",
        f"- **Environment:** Python {environment['python']} on {environment['platform']} "
        f"({environment['cpu_count']} CPUs)",
        "",
        "End-to-end workflow latency (investigate -> retrieve -> diagnose -> plan -> approval decision).",
        "",
        "| Concurrency | Runs | Errors | Throughput (runs/s) | p50 (ms) | p95 (ms) | p99 (ms) | Max (ms) |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for level in benchmark["levels"]:
        latency = level["latency_ms"]
        lines.append(
            f"| {level['concurrency']} | {level['runs']} | {level['errors']} "
            f"| {level['throughput_per_s']:.1f} | {latency['p50']:.1f} | {latency['p95']:.1f} "
            f"| {latency['p99']:.1f} | {latency['max']:.1f} |"
        )
    return "\n".join(lines) + "\n"
