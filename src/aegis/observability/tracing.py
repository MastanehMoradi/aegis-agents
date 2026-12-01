from __future__ import annotations

import time
import uuid
from contextvars import ContextVar
from dataclasses import dataclass, field
from typing import Any
from contextlib import contextmanager

from aegis.observability.otel_setup import get_tracer


_current_span: ContextVar[str | None] = ContextVar(
    "current_span",
    default=None,
)


@dataclass
class Span:
    trace_id: str
    span_id: str
    parent_span_id: str | None
    name: str
    start_time: float
    end_time: float | None = None
    status: str = "running"
    attributes: dict[str, Any] = field(default_factory=dict)
    error: str | None = None

    @property
    def duration_ms(self) -> float | None:
        if self.end_time is None:
            return None

        return (self.end_time - self.start_time) * 1000


class ObservabilityTracker:

    def __init__(self):
        self.spans: list[Span] = []
        self.tracer = get_tracer()

    def start_span(
        self,
        trace_id: str,
        name: str,
        attributes: dict[str, Any] | None = None,
    ) -> Span:

        parent_span_id = _current_span.get()

        span = Span(
            trace_id=trace_id,
            span_id=str(uuid.uuid4()),
            parent_span_id=parent_span_id,
            name=name,
            start_time=time.perf_counter(),
            attributes=attributes or {},
        )

        self.spans.append(span)
        return span

    def finish_span(
        self,
        span: Span,
        *,
        error: Exception | None = None,
    ) -> None:

        span.end_time = time.perf_counter()

        if error:
            span.status = "error"
            span.error = type(error).__name__
        else:
            span.status = "ok"

    def set_attribute(
        self,
        span: Span,
        key: str,
        value: Any,
    ) -> None:
        span.attributes[key] = value


# ContextVar is designed to keep context isolated across asynchronous tasks.
    @contextmanager
    def traced_operation(
        tracker: ObservabilityTracker,
        trace_id: str,
        name: str,
        attributes: dict[str, Any] | None = None,
    ):
        span = tracker.start_span(
            trace_id=trace_id,
            name=name,
            attributes=attributes,
        )

        token = _current_span.set(span.span_id)

        try:
            yield span

        except Exception as exc:
            tracker.finish_span(span, error=exc)
            raise

        else:
            tracker.finish_span(span)

        finally:
            _current_span.reset(token)


    # for open telemetry integration, the traced_operation context manager ensures that spans are properly started and finished, and that the current span context is maintained across asynchronous tasks.
    @contextmanager
    def trace_operation(
        self,
        trace_id: str,
        operation: str,
        agent_name: str,
    ):
        with self.tracer.start_as_current_span(operation) as span:

            span.set_attribute("aegis.trace_id", trace_id)
            span.set_attribute("aegis.operation", operation)
            span.set_attribute("aegis.agent_name", agent_name)

            try:
                yield span

            except Exception as exc:
                span.record_exception(exc)
                span.set_status(
                    Status(StatusCode.ERROR, str(exc))
                )
                raise

    def add_attribute(self, span, key: str, value):
        span.set_attribute(key, value)