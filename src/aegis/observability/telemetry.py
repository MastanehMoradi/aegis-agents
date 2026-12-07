"""Single entry point for traces, metrics and logs emitted by Aegis components."""

import logging
from collections import deque
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import datetime, timezone
from typing import Any, Literal

from langgraph.errors import GraphBubbleUp
from opentelemetry import trace
from opentelemetry.trace import Span, Status, StatusCode
from pydantic import BaseModel, Field

from aegis.observability.metrics import AegisMetrics

logger = logging.getLogger("aegis.telemetry")

AttributeValue = str | bool | int | float


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class LLMCallRecord(BaseModel):
    trace_id: str | None = None
    task: str
    profile: str
    provider: str
    model_name: str
    input_tokens: int = Field(default=0, ge=0)
    output_tokens: int = Field(default=0, ge=0)
    cost_usd: float = Field(default=0.0, ge=0)
    latency_ms: float = Field(ge=0)
    status: Literal["success", "failure"]
    error_type: str | None = None
    timestamp: datetime = Field(default_factory=_utcnow)

    @property
    def total_tokens(self) -> int:
        return self.input_tokens + self.output_tokens


class ToolCallRecord(BaseModel):
    trace_id: str | None = None
    tool_name: str
    source: str
    status: Literal["success", "failure", "denied"]
    latency_ms: float = Field(ge=0)
    error_type: str | None = None
    timestamp: datetime = Field(default_factory=_utcnow)


def _clean_attributes(attributes: dict[str, Any]) -> dict[str, AttributeValue]:
    return {
        key: value if isinstance(value, (str, bool, int, float)) else str(value)
        for key, value in attributes.items()
        if value is not None
    }


class Telemetry:

    def __init__(
        self,
        metrics: AegisMetrics | None = None,
        tracer: trace.Tracer | None = None,
        max_records: int = 10_000,
    ):
        self.metrics = metrics or AegisMetrics()
        self.tracer = tracer or trace.get_tracer("aegis")
        self.llm_calls: deque[LLMCallRecord] = deque(maxlen=max_records)
        self.tool_calls: deque[ToolCallRecord] = deque(maxlen=max_records)

    @contextmanager
    def span(self, name: str, **attributes: Any) -> Iterator[Span]:
        with self.tracer.start_as_current_span(
            name,
            attributes=_clean_attributes(attributes),
            record_exception=False,
            set_status_on_exception=False,
        ) as span:
            try:
                yield span
            except GraphBubbleUp:
                # LangGraph control flow (e.g. approval interrupts), not a failure.
                raise
            except Exception as exc:
                span.record_exception(exc)
                span.set_status(Status(StatusCode.ERROR, type(exc).__name__))
                raise

    def record_llm_call(self, record: LLMCallRecord) -> None:
        self.llm_calls.append(record)

        attributes = {
            "task": record.task,
            "provider": record.provider,
            "model": record.model_name,
            "status": record.status,
        }
        self.metrics.llm_requests.add(1, attributes=attributes)
        self.metrics.llm_duration.record(record.latency_ms / 1000, attributes=attributes)
        self.metrics.llm_tokens.add(record.total_tokens, attributes=attributes)
        self.metrics.llm_cost.add(record.cost_usd, attributes=attributes)

        logger.info("llm_call", extra=record.model_dump(mode="json"))

    def record_tool_call(self, record: ToolCallRecord) -> None:
        self.tool_calls.append(record)

        attributes = {
            "tool": record.tool_name,
            "source": record.source,
            "status": record.status,
        }
        self.metrics.tool_executions.add(1, attributes=attributes)
        self.metrics.tool_duration.record(record.latency_ms / 1000, attributes=attributes)

        log = logger.warning if record.status == "denied" else logger.info
        log("tool_call", extra=record.model_dump(mode="json"))

    def record_retrieval(self, source: str, result_count: int) -> None:
        attributes = {"source": source}
        self.metrics.retrieval_requests.add(1, attributes=attributes)
        self.metrics.retrieval_results.record(result_count, attributes=attributes)

    def record_node(self, node: str, duration_s: float, status: str) -> None:
        self.metrics.node_duration.record(
            duration_s,
            attributes={"node": node, "status": status},
        )

    def record_workflow(self, status: str, duration_s: float) -> None:
        self.metrics.workflow_runs.add(1, attributes={"status": status})
        self.metrics.workflow_duration.record(duration_s, attributes={"status": status})
        logger.info(
            "workflow_finished",
            extra={"status": status, "duration_s": round(duration_s, 3)},
        )
