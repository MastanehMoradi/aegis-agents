from opentelemetry import metrics


class AegisMetrics:
    """OTel instruments. They are no-ops until a MeterProvider is configured."""

    def __init__(self, meter: metrics.Meter | None = None):
        meter = meter or metrics.get_meter("aegis")

        self.workflow_runs = meter.create_counter(
            "aegis.workflow.runs",
            description="Workflow runs by final status",
            unit="1",
        )
        self.workflow_duration = meter.create_histogram(
            "aegis.workflow.duration",
            description="Workflow execution duration",
            unit="s",
        )
        self.node_duration = meter.create_histogram(
            "aegis.workflow.node.duration",
            description="Workflow node execution duration",
            unit="s",
        )

        self.llm_requests = meter.create_counter(
            "aegis.llm.requests",
            description="LLM requests by provider, model and status",
            unit="1",
        )
        self.llm_duration = meter.create_histogram(
            "aegis.llm.duration",
            description="LLM request duration",
            unit="s",
        )
        self.llm_tokens = meter.create_counter(
            "aegis.llm.tokens",
            description="LLM tokens consumed",
            unit="token",
        )
        self.llm_cost = meter.create_counter(
            "aegis.llm.cost",
            description="Estimated LLM cost",
            unit="USD",
        )

        self.tool_executions = meter.create_counter(
            "aegis.tool.executions",
            description="Tool executions by tool and status",
            unit="1",
        )
        self.tool_duration = meter.create_histogram(
            "aegis.tool.duration",
            description="Tool execution duration",
            unit="s",
        )

        self.retrieval_requests = meter.create_counter(
            "aegis.retrieval.requests",
            description="Retrieval queries by source",
            unit="1",
        )
        self.retrieval_results = meter.create_histogram(
            "aegis.retrieval.results",
            description="Number of results returned per retrieval",
            unit="1",
        )
