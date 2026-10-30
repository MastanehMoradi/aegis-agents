import json
import logging

import pytest

from src.aegis.observability import (
    observe_operation,
    log_event,
)


def test_log_event_emits_structured_json(caplog):
    with caplog.at_level(
        logging.INFO,
        logger="aegis",
    ):
        log_event(
            "investigation_started",
            trace_id="trace-test-1",
            incident_id="INC-4821",
        )

    record = json.loads(caplog.records[0].message)

    assert record["event"] == "investigation_started"
    assert record["trace_id"] == "trace-test-1"
    assert record["incident_id"] == "INC-4821"


def test_observe_operation_returns_result(caplog):
    with caplog.at_level(logging.INFO, logger="aegis"):
        result = observe_operation(
            "test_tool",
            "trace-test-2",
            lambda: {"ok": True},
        )

    assert result == {"ok": True}

    events = [
        json.loads(record.message)
        for record in caplog.records
    ]

    assert events[0]["event"] == "operation_started"
    assert events[1]["event"] == "operation_completed"
    assert events[1]["duration_ms"] >= 0


def test_observe_operation_logs_and_reraises(caplog):
    def fail():
        raise TimeoutError("Temporary failure")

    with caplog.at_level(logging.INFO, logger="aegis"):
        with pytest.raises(TimeoutError):
            observe_operation(
                "test_tool",
                "trace-test-3",
                fail,
            )

    events = [
        json.loads(record.message)
        for record in caplog.records
    ]

    assert events[-1]["event"] == "operation_failed"
    assert events[-1]["error_type"] == "TimeoutError"