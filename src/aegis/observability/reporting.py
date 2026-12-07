"""Offline aggregation of recorded LLM calls (latency, tokens, cost)."""

from collections import defaultdict
from collections.abc import Iterable

from aegis.observability.telemetry import LLMCallRecord


def percentile(values: list[float], p: float) -> float:
    if not values:
        return 0.0

    if not 0 <= p <= 100:
        raise ValueError("p must be between 0 and 100")

    ordered = sorted(values)
    index = (len(ordered) - 1) * p / 100
    lower = int(index)
    upper = min(lower + 1, len(ordered) - 1)

    return ordered[lower] + (index - lower) * (ordered[upper] - ordered[lower])


def summarize_llm_calls(records: Iterable[LLMCallRecord]) -> dict:
    records = list(records)
    total = len(records)
    failed = sum(record.status == "failure" for record in records)
    latencies = [record.latency_ms for record in records]

    tokens_by_task: dict[str, int] = defaultdict(int)
    calls_by_model: dict[str, int] = defaultdict(int)
    calls_by_provider: dict[str, int] = defaultdict(int)
    cost_by_trace: dict[str, float] = defaultdict(float)

    for record in records:
        tokens_by_task[record.task] += record.total_tokens
        calls_by_model[record.model_name] += 1
        calls_by_provider[record.provider] += 1
        if record.trace_id:
            cost_by_trace[record.trace_id] += record.cost_usd

    total_input = sum(record.input_tokens for record in records)
    total_output = sum(record.output_tokens for record in records)

    return {
        "total_calls": total,
        "successful_calls": total - failed,
        "failed_calls": failed,
        "failure_rate": failed / total if total else 0.0,
        "total_input_tokens": total_input,
        "total_output_tokens": total_output,
        "total_tokens": total_input + total_output,
        "total_cost_usd": sum(record.cost_usd for record in records),
        "latency_ms": {
            "average": sum(latencies) / total if total else 0.0,
            "p50": percentile(latencies, 50),
            "p95": percentile(latencies, 95),
            "p99": percentile(latencies, 99),
        },
        "tokens_by_task": dict(tokens_by_task),
        "calls_by_model": dict(calls_by_model),
        "calls_by_provider": dict(calls_by_provider),
        "cost_by_trace": dict(cost_by_trace),
    }
