from opentelemetry import metrics


class AegisMetrics:

    def __init__(self):
        meter = metrics.get_meter("aegis")

        # Workflow metrics
        self.workflow_started = meter.create_counter(
            "aegis.workflow.started",
            description="Number of started workflows",
            unit="1",
        )

        self.workflow_completed = meter.create_counter(
            "aegis.workflow.completed",
            description="Number of successfully completed workflows",
            unit="1",
        )

        self.workflow_failed = meter.create_counter(
            "aegis.workflow.failed",
            description="Number of failed workflows",
            unit="1",
        )

        self.workflow_duration = meter.create_histogram(
            "aegis.workflow.duration",
            description="Workflow execution duration",
            unit="s",
        )

        # LLM metrics
        self.llm_requests = meter.create_counter(
            "aegis.llm.requests",
            description="Number of LLM requests",
            unit="1",
        )

        self.llm_errors = meter.create_counter(
            "aegis.llm.errors",
            description="Number of failed LLM requests",
            unit="1",
        )

        self.llm_duration = meter.create_histogram(
            "aegis.llm.duration",
            description="LLM request duration",
            unit="s",
        )

        self.llm_tokens = meter.create_counter(
            "aegis.llm.tokens",
            description="Total LLM tokens consumed",
            unit="token",
        )

        # Tool metrics
        self.tool_executions = meter.create_counter(
            "aegis.tool.executions",
            description="Number of tool executions",
            unit="1",
        )

        self.tool_duration = meter.create_histogram(
            "aegis.tool.duration",
            description="Tool execution duration",
            unit="s",
        )