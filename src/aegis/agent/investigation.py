from aegis.agent import state
from src.aegis.agents.models import (
    EvidenceItem,
    InvestigationReport,
)
from concurrent.futures import ThreadPoolExecutor

class InvestigationAgent:

    def __init__(self, tool_registry):
        self.tool_registry = tool_registry

    def collect_monitoring_data(
        self,
        service_name: str,
        tool_registry,
    ) -> dict:

        with ThreadPoolExecutor(max_workers=3) as executor:

            health_future = executor.submit(
                tool_registry.execute,
                "get_service_health",
                {"service_name": service_name},
            )

            metrics_future = executor.submit(
                tool_registry.execute,
                "get_metrics",
                {"service_name": service_name},
            )

            logs_future = executor.submit(
                tool_registry.execute,
                "search_logs",
                {
                    "service_name": service_name,
                    "query": "error OR timeout OR failed",
                },
            )

            return {
                "health": health_future.result(),
                "metrics": metrics_future.result(),
                "logs": logs_future.result(),
            }

        
    def investigate(
        self,
        incident_id: str,
    ) -> InvestigationReport:

        incident = self.tool_registry.execute(
            "get_incident",
            {"incident_id": incident_id},
        )

        service_name = incident["service_name"]

        health = self.tool_registry.execute(
            "get_service_health",
            {"service_name": service_name},
        )

        metrics = self.tool_registry.execute(
            "get_metrics",
            {"service_name": service_name},
        )

        logs = self.tool_registry.execute(
            "search_logs",
            {
                "service_name": service_name,
                "query": "error OR timeout OR failed",
            },
        )

        evidence = [
            EvidenceItem(
                source="service_health",
                description="Service health status",
                observed_value=str(health["status"]),
                confidence=1.0,
            ),
            EvidenceItem(
                source="metrics",
                description="Service error rate",
                observed_value=str(metrics["error_rate"]),
                confidence=1.0,
            ),
            EvidenceItem(
                source="logs",
                description="Relevant application logs",
                observed_value=str(logs),
                confidence=0.9,
            ),
        ]

        return InvestigationReport(
            incident_id=incident_id,
            service_name=service_name,
            evidence=evidence,
            investigation_summary=(
                f"Collected health, metrics and logs "
                f"for {service_name}."
            ),
        )

    def investigate_additional(
        self,
        incident_id: str,
        requested_evidence: list[str],
    ) -> InvestigationReport:

        # Reuse your existing incident lookup.
        incident = self.tool_registry.execute(
            "get_incident",
            {"incident_id": incident_id},
        )

        service_name = incident["service_name"]

        evidence = []

        for requested_item in requested_evidence:

            item = requested_item.lower()

            if "database" in item or "connection pool" in item:

                metrics = self.tool_registry.execute(
                    "get_metrics",
                    {"service_name": service_name},
                )

                evidence.append(
                    EvidenceItem(
                        source="additional_metrics",
                        description=requested_item,
                        observed_value=str(metrics),
                        confidence=0.9,
                    )
                )

            elif "deployment" in item:

                # Add a deployment-history tool to your registry
                # before enabling this branch.
                deployments = self.tool_registry.execute(
                    "get_deployment_history",
                    {"service_name": service_name},
                )

                evidence.append(
                    EvidenceItem(
                        source="deployment_history",
                        description=requested_item,
                        observed_value=str(deployments),
                        confidence=0.9,
                    )
                )

        return InvestigationReport(
            incident_id=incident_id,
            service_name=service_name,
            evidence=evidence,
            investigation_summary=(
                "Additional investigation completed."
            ),
        )


    def investigate_component(state):

        task_type = state["task_type"]

        if task_type == "logs":
            result = search_logs_for_service(
                state["service_name"]
            )

        elif task_type == "metrics":
            result = get_service_metrics(
                state["service_name"]
            )

        else:
            result = get_database_health(
                state["service_name"]
            )

        return {
            "results": [{
                "task_type": task_type,
                "result": result,
            }]
        }