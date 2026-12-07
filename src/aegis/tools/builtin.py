"""Built-in tools backed by in-memory demo data. Replace handlers with real backends."""

import threading
from datetime import datetime, timezone
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from aegis.security.context import ExecutionContext
from aegis.tools.definition import ToolDefinition
from aegis.tools.registry import ToolRegistry

SERVICE_NAME_PATTERN = r"^[a-z][a-z0-9-]{1,62}$"

Severity = Literal["low", "medium", "high", "critical"]


class Incident(BaseModel):
    incident_id: str = Field(min_length=1, max_length=50)
    service_name: str = Field(pattern=SERVICE_NAME_PATTERN)
    severity: Severity
    description: str = Field(min_length=1, max_length=5_000)
    status: str = "open"
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class IncidentRepository:
    """Tenant-scoped incident store shared by the API and the get_incident tool."""

    def __init__(self) -> None:
        self._incidents: dict[tuple[str, str], Incident] = {}
        self._lock = threading.Lock()

    def add(self, tenant_id: str, incident: Incident) -> Incident:
        key = (tenant_id, incident.incident_id)
        with self._lock:
            if key in self._incidents:
                raise ValueError(f"Incident already exists: {incident.incident_id}")
            self._incidents[key] = incident
        return incident

    def get(self, tenant_id: str, incident_id: str) -> Incident | None:
        with self._lock:
            return self._incidents.get((tenant_id, incident_id))


DEMO_INCIDENTS = [
    Incident(
        incident_id="INC-4821",
        service_name="payment-service",
        severity="high",
        description="Payment service is returning HTTP 500 errors.",
    ),
    Incident(
        incident_id="INC-1001",
        service_name="user-service",
        severity="medium",
        description="User profile requests are intermittently failing.",
    ),
]

_SERVICE_HEALTH: dict[str, dict[str, Any]] = {
    "payment-service": {
        "status": "degraded",
        "error_rate": 0.37,
        "latency_ms": 840,
        "requests_per_second": 1250,
        "cpu_percent": 62,
        "memory_percent": 71,
    },
    "user-service": {
        "status": "healthy",
        "error_rate": 0.02,
        "latency_ms": 120,
        "requests_per_second": 430,
        "cpu_percent": 41,
        "memory_percent": 53,
    },
    "checkout-service": {
        "status": "degraded",
        "error_rate": 0.12,
        "latency_ms": 650,
        "requests_per_second": 610,
        "cpu_percent": 48,
        "memory_percent": 60,
    },
    "order-service": {
        "status": "degraded",
        "error_rate": 0.31,
        "latency_ms": 2100,
        "requests_per_second": 220,
        "cpu_percent": 88,
        "memory_percent": 97,
    },
    "inventory-service": {
        "status": "degraded",
        "error_rate": 0.18,
        "latency_ms": 1500,
        "requests_per_second": 340,
        "cpu_percent": 22,
        "memory_percent": 45,
    },
    "auth-service": {
        "status": "down",
        "error_rate": 0.52,
        "latency_ms": 4800,
        "requests_per_second": 2900,
        "cpu_percent": 71,
        "memory_percent": 66,
    },
    "notification-service": {
        "status": "degraded",
        "error_rate": 0.06,
        "latency_ms": 300,
        "requests_per_second": 90,
        "cpu_percent": 15,
        "memory_percent": 38,
    },
    "search-service": {
        "status": "healthy",
        "error_rate": 0.01,
        "latency_ms": 180,
        "requests_per_second": 800,
        "cpu_percent": 35,
        "memory_percent": 50,
    },
    "reporting-service": {
        "status": "healthy",
        "error_rate": 0.01,
        "latency_ms": 210,
        "requests_per_second": 40,
        "cpu_percent": 20,
        "memory_percent": 42,
    },
}

_LOGS: dict[str, list[str]] = {
    "payment-service": [
        "ERROR Database connection timeout",
        "ERROR Connection pool exhausted",
        "ERROR Failed to process payment request",
    ],
    "user-service": [
        "WARN Slow response from profile cache",
    ],
    "checkout-service": [
        "ERROR Database connection timeout after 30000ms",
        "ERROR Failed to reserve cart: connection pool exhausted (active=20, max=20)",
    ],
    "order-service": [
        "ERROR java.lang.OutOfMemoryError: Java heap space",
        "ERROR Container order-service-7f9c OOMKilled, restarting",
        "ERROR Failed to process order batch",
    ],
    "inventory-service": [
        "ERROR Upstream warehouse-api request timeout after 5000ms",
        "ERROR Failed to fetch stock levels: upstream returned HTTP 503",
    ],
    "auth-service": [
        "ERROR Connection pool exhausted (active=50, max=50)",
        "ERROR Failed to validate session token",
    ],
    "notification-service": [
        "ERROR Failed to send email: SMTP relay rejected message (550)",
    ],
    "search-service": [],
    "reporting-service": [
        "ERROR Telemetry exporter connection timeout; metrics dropped, requests unaffected",
    ],
}


class Arguments(BaseModel):
    model_config = ConfigDict(extra="forbid")


class GetIncidentArguments(Arguments):
    incident_id: str = Field(min_length=1, max_length=50)


class ServiceArguments(Arguments):
    service_name: str = Field(pattern=SERVICE_NAME_PATTERN)


class SearchLogsArguments(ServiceArguments):
    query: str = Field(min_length=1, max_length=200)


def _service_health(service_name: str) -> dict[str, Any]:
    health = _SERVICE_HEALTH.get(service_name)
    if health is None:
        raise ValueError(f"Service '{service_name}' was not found")
    return health


def get_service_health(service_name: str) -> dict[str, Any]:
    health = _service_health(service_name)
    return {
        "service": service_name,
        "status": health["status"],
        "cpu_percent": health["cpu_percent"],
        "memory_percent": health["memory_percent"],
    }


def get_metrics(service_name: str) -> dict[str, Any]:
    health = _service_health(service_name)
    return {
        "service": service_name,
        "requests_per_second": health["requests_per_second"],
        "error_rate": health["error_rate"],
        "latency_ms": health["latency_ms"],
    }


def search_logs(service_name: str, query: str) -> dict[str, Any]:
    terms = [term.strip().lower() for term in query.split(" OR ") if term.strip()]
    return {
        "service": service_name,
        "query": query,
        "logs": [
            line
            for line in _LOGS.get(service_name, [])
            if any(term in line.lower() for term in terms)
        ],
    }


def rollback_deployment(service_name: str) -> dict[str, Any]:
    _service_health(service_name)
    return {"service": service_name, "action": "rollback_deployment", "status": "succeeded"}


def restart_service(service_name: str) -> dict[str, Any]:
    _service_health(service_name)
    return {"service": service_name, "action": "restart_service", "status": "succeeded"}


def create_builtin_registry(incidents: IncidentRepository) -> ToolRegistry:

    def get_incident(incident_id: str, context: ExecutionContext) -> dict[str, Any]:
        incident = incidents.get(context.tenant_id, incident_id)
        if incident is None:
            raise ValueError(f"Incident '{incident_id}' was not found")
        return incident.model_dump(mode="json")

    registry = ToolRegistry()

    for tool in (
        ToolDefinition(
            name="get_incident",
            description="Retrieve details about a specific incident.",
            handler=get_incident,
            argument_model=GetIncidentArguments,
            needs_context=True,
        ),
        ToolDefinition(
            name="get_service_health",
            description="Retrieve the current health of a service.",
            handler=get_service_health,
            argument_model=ServiceArguments,
        ),
        ToolDefinition(
            name="get_metrics",
            description="Retrieve error rate, latency and throughput for a service.",
            handler=get_metrics,
            argument_model=ServiceArguments,
        ),
        ToolDefinition(
            name="search_logs",
            description="Search application logs for a service ('a OR b' syntax).",
            handler=search_logs,
            argument_model=SearchLogsArguments,
        ),
        ToolDefinition(
            name="rollback_deployment",
            description="Roll back a service to its previous deployment.",
            handler=rollback_deployment,
            argument_model=ServiceArguments,
            read_only=False,
        ),
        ToolDefinition(
            name="restart_service",
            description="Restart all instances of a service.",
            handler=restart_service,
            argument_model=ServiceArguments,
            read_only=False,
        ),
    ):
        registry.register(tool)

    return registry
