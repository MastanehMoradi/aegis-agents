from aegis.observability.reporting import percentile, summarize_llm_calls
from aegis.observability.telemetry import LLMCallRecord


def make_record(task, latency, input_tokens, output_tokens, status="success", cost=0.0):
    return LLMCallRecord(
        trace_id="trace-1",
        task=task,
        profile="openai_reasoning",
        provider="openai",
        model_name="example-model-a",
        input_tokens=input_tokens,
        output_tokens=output_tokens,
        cost_usd=cost,
        latency_ms=latency,
        status=status,
    )


def test_summarizes_calls():
    summary = summarize_llm_calls(
        [
            make_record("diagnosis", 1000, 100, 50, cost=0.01),
            make_record("remediation_planning", 2000, 200, 100, cost=0.02),
            make_record("retrieval_planning", 500, 50, 25, status="failure"),
        ]
    )

    assert summary["total_calls"] == 3
    assert summary["failed_calls"] == 1
    assert summary["failure_rate"] == 1 / 3
    assert summary["total_tokens"] == 525
    assert summary["cost_by_trace"]["trace-1"] == 0.03


def test_percentile():
    values = [10, 20, 30, 40, 50]

    assert percentile(values, 50) == 30
    assert percentile(values, 0) == 10
    assert percentile(values, 100) == 50
    assert percentile([], 95) == 0
