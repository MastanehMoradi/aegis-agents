"""OpenTelemetry tracing/metrics providers and structured JSON logging."""

import json
import logging
import sys
from datetime import datetime, timezone

from opentelemetry import metrics, trace
from opentelemetry.sdk.metrics import MeterProvider
from opentelemetry.sdk.metrics.export import (
    ConsoleMetricExporter,
    PeriodicExportingMetricReader,
)
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import (
    BatchSpanProcessor,
    ConsoleSpanExporter,
)

_configured = False

_STANDARD_LOG_ATTRS = set(
    logging.LogRecord("", 0, "", 0, "", None, None).__dict__
) | {"message", "asctime"}


class JsonLogFormatter(logging.Formatter):
    """One JSON object per line, correlated with the active trace."""

    def format(self, record: logging.LogRecord) -> str:
        payload = {
            "timestamp": datetime.fromtimestamp(
                record.created, tz=timezone.utc
            ).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }

        payload.update(
            {
                key: value
                for key, value in record.__dict__.items()
                if key not in _STANDARD_LOG_ATTRS and not key.startswith("_")
            }
        )

        # Separate keys so record fields (e.g. the workflow trace_id) cannot overwrite them.
        span_context = trace.get_current_span().get_span_context()
        if span_context.is_valid:
            payload["otel_trace_id"] = format(span_context.trace_id, "032x")
            payload["otel_span_id"] = format(span_context.span_id, "016x")

        if record.exc_info:
            payload["exception"] = self.formatException(record.exc_info)

        return json.dumps(payload, default=str)


def configure_logging(level: str = "INFO") -> None:
    handler = logging.StreamHandler(sys.stderr)
    handler.setFormatter(JsonLogFormatter())

    logger = logging.getLogger("aegis")
    logger.handlers[:] = [handler]
    logger.setLevel(level.upper())
    logger.propagate = False


def configure_observability(
    *,
    service_name: str = "aegis-agent",
    service_version: str = "0.1.0",
    environment: str = "development",
    console_exporters: bool = False,
    log_level: str = "INFO",
) -> None:
    """Install global OTel providers once. Exporters are opt-in to keep the CLI quiet."""
    global _configured

    configure_logging(log_level)

    if _configured:
        return

    resource = Resource.create(
        {
            "service.name": service_name,
            "service.version": service_version,
            "deployment.environment": environment,
        }
    )

    tracer_provider = TracerProvider(resource=resource)
    metric_readers = []

    if console_exporters:
        tracer_provider.add_span_processor(
            BatchSpanProcessor(ConsoleSpanExporter())
        )
        metric_readers.append(
            PeriodicExportingMetricReader(
                ConsoleMetricExporter(),
                export_interval_millis=10_000,
            )
        )

    trace.set_tracer_provider(tracer_provider)
    metrics.set_meter_provider(
        MeterProvider(resource=resource, metric_readers=metric_readers)
    )
    _configured = True
