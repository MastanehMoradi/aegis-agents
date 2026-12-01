from aegis.observability.metrics_aggregator import (
    MetricsAggregator,
    percentile,
)


class MonitoringService:

    def __init__(
        self,
        events,
        cost_calculator,
    ):
        self.events = events
        self.cost_calculator = cost_calculator

    def generate_report(self):

        aggregator = MetricsAggregator(
            self.events
        )

        metrics = aggregator.aggregate()

        costs_by_run = {}

        for event in self.events:

            cost = self.cost_calculator.calculate(
                model_name=event.model_name,
                input_tokens=event.input_tokens,
                output_tokens=event.output_tokens,
            )

            costs_by_run.setdefault(
                event.run_id,
                0.0,
            )

            costs_by_run[event.run_id] += cost

        latencies = [
            event.latency_ms
            for event in self.events
        ]

        metrics["latency_percentiles"] = {
            "p50_ms": percentile(latencies, 50),
            "p95_ms": percentile(latencies, 95),
            "p99_ms": percentile(latencies, 99),
        }

        metrics["estimated_cost_by_run"] = (
            costs_by_run
        )

        metrics["estimated_total_cost_usd"] = (
            sum(costs_by_run.values())
        )

        return metrics