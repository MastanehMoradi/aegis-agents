from typing import Any, Literal

from pydantic import BaseModel


class EvidenceItem(BaseModel):
    source_type: Literal[
        "monitoring",
        "incident",
        "runbook",
        "historical_memory",
    ]
    source: str
    content: dict[str, Any]


def classify_tool_source(tool_name: str) -> str:
    if tool_name in {
        "get_service_health",
        "get_metrics",
        "search_logs",
    }:
        return "monitoring"

    if tool_name == "get_incident":
        return "incident"

    if tool_name == "search_runbooks":
        return "runbook"

    if tool_name == "search_incident_memory":
        return "historical_memory"

    raise ValueError(
        f"Unknown evidence-producing tool: {tool_name}"
    )