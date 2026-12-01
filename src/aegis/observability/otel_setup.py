# src/aegis/observability/otel_setup.py

from opentelemetry import trace
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import (
    SimpleSpanProcessor,
    ConsoleSpanExporter,
)
from opentelemetry import metrics
from opentelemetry.sdk.metrics import MeterProvider
from opentelemetry.sdk.metrics.export import (
    ConsoleMetricExporter,
    PeriodicExportingMetricReader,
)


def configure_tracing():
    resource = Resource.create({
        "service.name": "aegis-agent",
        "service.version": "1.0.0",
        "deployment.environment": "development",
    })

    provider = TracerProvider(resource=resource)

    # Print completed spans to the console
    processor = SimpleSpanProcessor(ConsoleSpanExporter())
    provider.add_span_processor(processor)

    trace.set_tracer_provider(provider)

    return trace.get_tracer("aegis")


def get_tracer():
    return trace.get_tracer("aegis")


def configure_metrics():

    exporter = ConsoleMetricExporter()

    reader = PeriodicExportingMetricReader(
        exporter,
        export_interval_millis=10000,
    )

    provider = MeterProvider(
        metric_readers=[reader]
    )

    metrics.set_meter_provider(provider)