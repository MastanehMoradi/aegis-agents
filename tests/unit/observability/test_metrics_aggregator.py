from datetime import datetime, timezone

from aegis.observability.metrics_aggregator import (
    MetricsAggregator,
    percentile,
)
from aegis.observability.schemas import LLMCallTelemetry


def make_event(
    agent,
    latency,
    input_tokens,
    output_tokens,
    status="success",
):

    return LLMCallTelemetry(
        event_id=f"event-{agent}",
        run_id="run-1",
        incident_id="incident-1",
        agent_name=agent,
        provider="openai",
        model_name="example-model-a",
        input_tokens=input_tokens,
        output_tokens=output_tokens,
        latency_ms=latency,
        status=status,
        timestamp=datetime.now(timezone.utc),
    )


def test_aggregates_calls():

    events = [
        make_event(
            "diagnosis",
            1000,
            100,
            50,
        ),
        make_event(
            "planning",
            2000,
            200,
            100,
        ),
        make_event(
            "retrieval_planner",
            500,
            50,
            25,
            status="failure",
        ),
    ]

    aggregator = MetricsAggregator(events)

    result = aggregator.aggregate()

    assert result["total_calls"] == 3

    assert result["successful_calls"] == 2

    assert result["failed_calls"] == 1

    assert result["failure_rate"] == 1 / 3

    assert result["total_input_tokens"] == 350

    assert result["total_output_tokens"] == 175

    assert result["total_tokens"] == 525


def test_percentile():

    values = [10, 20, 30, 40, 50]

    assert percentile(values, 50) == 30

    assert percentile(values, 0) == 10

    assert percentile(values, 100) == 50


def test_empty_percentile():

    assert percentile([], 95) == 0