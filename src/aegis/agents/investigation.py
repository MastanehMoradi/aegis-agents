"""Collects read-only evidence for an incident through the secure tool executor."""

import asyncio
from dataclasses import dataclass
from typing import Any

from aegis.agents.models import EvidenceItem, InvestigationReport
from aegis.security.context import ExecutionContext
from aegis.tools.executor import SecureToolExecutor, ToolResult

LOG_QUERY = "error OR timeout OR failed OR exhausted"

# Extra evidence collected when the tool is available (e.g. discovered over MCP).
OPTIONAL_SERVICE_TOOLS = {
    "monitoring__get_recent_deployments": "Recent deployments",
}


@dataclass
class ToolCallSummary:
    tool_name: str
    status: str
    detail: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {"tool_name": self.tool_name, "status": self.status, "detail": self.detail}


class InvestigationAgent:

    def __init__(self, tools: SecureToolExecutor):
        self.tools = tools

    async def investigate(
        self,
        incident_id: str,
        context: ExecutionContext,
    ) -> tuple[InvestigationReport, list[ToolCallSummary]]:
        calls: list[ToolCallSummary] = []

        # The incident lookup is mandatory; failures abort the investigation.
        incident = await self.tools.execute(
            "get_incident", {"incident_id": incident_id}, context
        )
        calls.append(ToolCallSummary("get_incident", "success"))
        service = incident.output["service_name"]

        requests: dict[str, dict[str, Any]] = {
            "get_service_health": {"service_name": service},
            "get_metrics": {"service_name": service},
            "search_logs": {"service_name": service, "query": LOG_QUERY},
        }
        requests.update(
            {
                name: {"service_name": service}
                for name in OPTIONAL_SERVICE_TOOLS
                if self.tools.registry.has(name)
            }
        )

        outcomes = await asyncio.gather(
            *(self.tools.execute(name, args, context) for name, args in requests.items()),
            return_exceptions=True,
        )

        results: dict[str, ToolResult] = {}
        unknowns: list[str] = []

        for name, outcome in zip(requests, outcomes):
            if isinstance(outcome, BaseException):
                calls.append(ToolCallSummary(name, "failed", type(outcome).__name__))
                unknowns.append(f"{name} unavailable: {outcome}")
            else:
                calls.append(ToolCallSummary(name, "success"))
                results[name] = outcome

        evidence = [
            EvidenceItem(
                evidence_id="incident-1",
                source="incident",
                description="Reported incident",
                observed_value=incident.output["description"],
                confidence=1.0,
                flags=incident.flags,
            )
        ]
        evidence.extend(_monitoring_evidence(results))

        logs = results.get("search_logs")
        log_lines = logs.output.get("logs", []) if logs else []
        evidence.extend(
            EvidenceItem(
                evidence_id=f"logs-{index}",
                source="logs",
                description="Application log entry",
                observed_value=line,
                confidence=0.9,
                flags=logs.flags,
            )
            for index, line in enumerate(log_lines, start=1)
        )
        if logs and not log_lines:
            unknowns.append("No matching error logs found")

        for index, (name, description) in enumerate(OPTIONAL_SERVICE_TOOLS.items(), start=1):
            if name in results:
                evidence.append(
                    EvidenceItem(
                        evidence_id=f"external-{index}",
                        source=name,
                        description=description,
                        observed_value=str(results[name].output),
                        confidence=0.8,
                        flags=results[name].flags,
                    )
                )

        report = InvestigationReport(
            incident_id=incident_id,
            service_name=service,
            reported_severity=incident.output.get("severity"),
            evidence=evidence,
            unknowns=unknowns,
            investigation_summary=(
                f"Collected {len(evidence)} evidence items for {service} "
                f"using {len(results) + 1} tools."
            ),
        )
        return report, calls


def _monitoring_evidence(results: dict[str, ToolResult]) -> list[EvidenceItem]:
    evidence = []

    health = results.get("get_service_health")
    if health:
        evidence.append(
            EvidenceItem(
                evidence_id="health-1",
                source="service_health",
                description="Service health status",
                observed_value=str(health.output.get("status")),
                confidence=1.0,
            )
        )

    metrics = results.get("get_metrics")
    if metrics:
        evidence.extend(
            [
                EvidenceItem(
                    evidence_id="metrics-1",
                    source="metrics",
                    description="Service error rate",
                    observed_value=str(metrics.output.get("error_rate")),
                    confidence=1.0,
                ),
                EvidenceItem(
                    evidence_id="metrics-2",
                    source="metrics",
                    description="Service latency (ms)",
                    observed_value=str(metrics.output.get("latency_ms")),
                    confidence=1.0,
                ),
            ]
        )

    return evidence
