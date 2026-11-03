from concurrent.futures import ThreadPoolExecutor
from typing import Any

from aegis.agents.models import EvidenceItem, InvestigationReport
from aegis.tools.registry import ToolRegistry

LOG_QUERY = "error OR timeout OR failed"


class InvestigationAgent:
    """Collects read-only evidence for an incident using the tool registry."""

    def __init__(self, tool_registry: ToolRegistry) -> None:
        self._tools = tool_registry

    def investigate(self, incident_id: str) -> InvestigationReport:
        incident = self._tools.execute(
            "get_incident", {"incident_id": incident_id}
        )
        service_name = incident["service"]

        monitoring = self._collect_monitoring_data(service_name)

        evidence = [
            EvidenceItem(
                evidence_id="incident-1",
                source="incident",
                description="Reported incident",
                observed_value=incident["description"],
                confidence=1.0,
            ),
            EvidenceItem(
                evidence_id="health-1",
                source="service_health",
                description="Service health status",
                observed_value=str(monitoring["health"]["status"]),
                confidence=1.0,
            ),
            EvidenceItem(
                evidence_id="metrics-1",
                source="metrics",
                description="Service error rate",
                observed_value=str(monitoring["metrics"]["error_rate"]),
                confidence=1.0,
            ),
            EvidenceItem(
                evidence_id="metrics-2",
                source="metrics",
                description="Service latency (ms)",
                observed_value=str(monitoring["metrics"]["latency_ms"]),
                confidence=1.0,
            ),
        ]

        log_lines = monitoring["logs"]["logs"]
        evidence.extend(
            EvidenceItem(
                evidence_id=f"logs-{index}",
                source="logs",
                description="Application log entry",
                observed_value=line,
                confidence=0.9,
            )
            for index, line in enumerate(log_lines, start=1)
        )

        return InvestigationReport(
            incident_id=incident_id,
            service_name=service_name,
            evidence=evidence,
            unknowns=[] if log_lines else ["No matching error logs found"],
            investigation_summary=(
                f"Collected incident details, health, metrics and "
                f"logs for {service_name}."
            ),
        )

    def _collect_monitoring_data(
        self,
        service_name: str,
    ) -> dict[str, dict[str, Any]]:
        """Query health, metrics and logs in parallel."""
        requests = {
            "health": ("get_service_health", {"service_name": service_name}),
            "metrics": ("get_metrics", {"service_name": service_name}),
            "logs": (
                "search_logs",
                {"service_name": service_name, "query": LOG_QUERY},
            ),
        }

        with ThreadPoolExecutor(max_workers=len(requests)) as executor:
            futures = {
                key: executor.submit(self._tools.execute, name, arguments)
                for key, (name, arguments) in requests.items()
            }
            return {key: future.result() for key, future in futures.items()}


    def retrieve_historical_memory(
        incident_id: str,
        service_name: str,
        symptoms: list[str],
        memory_store,
    ):
        return memory_store.search_by_symptoms(
            service_name=service_name,
            symptoms=symptoms,
            limit=5,
        )
