from collections import defaultdict

from aegis.observability.schemas import LLMCallTelemetry


class MetricsAggregator:

    def __init__(self, events):
        self.events = events

    def aggregate(self):

        total_calls = len(self.events)

        successful_calls = sum(
            event.status == "success"
            for event in self.events
        )

        failed_calls = sum(
            event.status == "failure"
            for event in self.events
        )

        total_input_tokens = sum(
            event.input_tokens
            for event in self.events
        )

        total_output_tokens = sum(
            event.output_tokens
            for event in self.events
        )

        total_latency_ms = sum(
            event.latency_ms
            for event in self.events
        )

        total_retries = sum(
            event.retry_count
            for event in self.events
        )

        latency_by_agent = defaultdict(list)

        tokens_by_agent = defaultdict(int)

        calls_by_model = defaultdict(int)

        calls_by_provider = defaultdict(int)

        for event in self.events:

            latency_by_agent[
                event.agent_name
            ].append(event.latency_ms)

            tokens_by_agent[
                event.agent_name
            ] += (
                event.input_tokens
                + event.output_tokens
            )

            calls_by_model[event.model_name] += 1

            calls_by_provider[event.provider] += 1

        average_latency_ms = (
            total_latency_ms / total_calls
            if total_calls
            else 0.0
        )

        failure_rate = (
            failed_calls / total_calls
            if total_calls
            else 0.0
        )

        return {
            "total_calls": total_calls,
            "successful_calls": successful_calls,
            "failed_calls": failed_calls,
            "failure_rate": failure_rate,
            "total_input_tokens": total_input_tokens,
            "total_output_tokens": total_output_tokens,
            "total_tokens": (
                total_input_tokens
                + total_output_tokens
            ),
            "total_retries": total_retries,
            "average_latency_ms": average_latency_ms,
            "latency_by_agent": dict(
                latency_by_agent
            ),
            "tokens_by_agent": dict(
                tokens_by_agent
            ),
            "calls_by_model": dict(
                calls_by_model
            ),
            "calls_by_provider": dict(
                calls_by_provider
            ),
        }

    def percentile(values: list[float], p: float) -> float:

        if not values:
            return 0.0

        if not 0 <= p <= 100:
            raise ValueError("p must be between 0 and 100")

        ordered = sorted(values)

        index = (len(ordered) - 1) * p / 100

        lower = int(index)
        upper = min(lower + 1, len(ordered) - 1)

        fraction = index - lower

        return (
            ordered[lower]
            + fraction
            * (ordered[upper] - ordered[lower])
        )


    def latency_percentiles(self):

        values = [
            event.latency_ms
            for event in self.events
        ]

        return {
            "p50_ms": percentile(values, 50),
            "p95_ms": percentile(values, 95),
            "p99_ms": percentile(values, 99),
        }


    def calculate_cost_by_incident(events):

        costs = {}

        for event in events:

            costs.setdefault(
                event.incident_id,
                0.0
            )

            costs[event.incident_id] += event.cost_usd

        return costs