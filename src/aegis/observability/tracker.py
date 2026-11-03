import time
import uuid

from contextlib import contextmanager
from datetime import datetime, timezone

from aegis.observability.models import (
    SpanRecord,
    LLMUsage,
)


class ObservabilityTracker:

    def __init__(self):

        self.spans: list[SpanRecord] = []
        self.llm_usage: list[LLMUsage] = []

    def start_span(
        self,
        trace_id: str,
        operation: str,
        agent_name: str | None = None,
        parent_span_id: str | None = None,
        attributes: dict | None = None,
    ) -> SpanRecord:

        span = SpanRecord(
            trace_id=trace_id,
            span_id=str(uuid.uuid4()),
            parent_span_id=parent_span_id,
            operation=operation,
            agent_name=agent_name,
            started_at=datetime.now(timezone.utc),
            attributes=attributes or {},
        )

        self.spans.append(span)

        return span

    def finish_span(
        self,
        span: SpanRecord,
        status: str = "success",
        error: str | None = None,
    ) -> None:

        ended_at = datetime.now(timezone.utc)

        span.ended_at = ended_at

        span.duration_ms = (
            ended_at - span.started_at
        ).total_seconds() * 1000

        span.status = status
        span.error = error

    def record_llm_usage(
        self,
        trace_id: str,
        span_id: str,
        model: str,
        input_tokens: int,
        output_tokens: int,
        estimated_cost_usd: float,
    ) -> None:

        self.llm_usage.append(
            LLMUsage(
                trace_id=trace_id,
                span_id=span_id,
                model=model,
                input_tokens=input_tokens,
                output_tokens=output_tokens,
                estimated_cost_usd=estimated_cost_usd,
            )
        )

    def get_trace(self, trace_id: str) -> list[SpanRecord]:

        return [
            span
            for span in self.spans
            if span.trace_id == trace_id
        ]

    def get_total_cost(self, trace_id: str) -> float:

        return sum(
            usage.estimated_cost_usd
            for usage in self.llm_usage
            if usage.trace_id == trace_id
        )

    @contextmanager
    def trace_operation(
        self,
        trace_id: str,
        operation: str,
        agent_name: str | None = None,
        parent_span_id: str | None = None,
        attributes: dict | None = None,
    ):

        span = self.start_span(
            trace_id=trace_id,
            operation=operation,
            agent_name=agent_name,
            parent_span_id=parent_span_id,
            attributes=attributes,
        )

        try:
            yield span

        except Exception as exc:

            self.finish_span(
                span,
                status="error",
                error=str(exc),
            )

            raise

        else:

            self.finish_span(
                span,
                status="success",
            )