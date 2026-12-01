from typing import Protocol

from aegis.observability.schemas import LLMCallTelemetry


class TelemetrySink(Protocol):

    async def write(
        self,
        event: LLMCallTelemetry,
    ) -> None:
        ...


class InMemoryTelemetrySink:

    def __init__(self):
        self.events: list[LLMCallTelemetry] = []

    async def write(
        self,
        event: LLMCallTelemetry,
    ) -> None:
        self.events.append(event)


class TelemetryCollector:

    def __init__(self, sink: TelemetrySink):
        self.sink = sink

    async def record_llm_call(
        self,
        event: LLMCallTelemetry,
    ) -> None:

        await self.sink.write(event)