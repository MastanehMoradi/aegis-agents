import json
import logging
from datetime import datetime, timezone
from typing import Any

from time import perf_counter
from collections.abc import Callable
from typing import TypeVar


logger = logging.getLogger("aegis")


def log_event(
    event: str,
    *,
    trace_id: str,
    **fields: Any,
) -> None:
    record = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "event": event,
        "trace_id": trace_id,
        **fields,
    }

    logger.info(
        json.dumps(record, default=str)
    )
    

T = TypeVar("T")


def observe_operation(
    operation_name: str,
    trace_id: str,
    operation: Callable[[], T],
) -> T:
    started = perf_counter()

    log_event(
        "operation_started",
        trace_id=trace_id,
        operation=operation_name,
    )

    try:
        result = operation()

        log_event(
            "operation_completed",
            trace_id=trace_id,
            operation=operation_name,
            duration_ms=round(
                (perf_counter() - started) * 1000, 2
            ),
        )

        return result

    except Exception as exc:
        log_event(
            "operation_failed",
            trace_id=trace_id,
            operation=operation_name,
            error_type=type(exc).__name__,
            duration_ms=round(
                (perf_counter() - started) * 1000, 2
            ),
        )
        raise


def log_llm_usage(
    *,
    trace_id: str,
    model: str,
    input_tokens: int,
    output_tokens: int,
    duration_ms: float,
) -> None:
    log_event(
        "llm_request_completed",
        trace_id=trace_id,
        model=model,
        input_tokens=input_tokens,
        output_tokens=output_tokens,
        total_tokens=input_tokens + output_tokens,
        duration_ms=round(duration_ms, 2),
    )