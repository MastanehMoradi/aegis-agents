"""Demo knowledge used when no real corpora are connected."""

from datetime import datetime, timezone

from aegis.memory.models import IncidentMemory
from aegis.memory.store import IncidentMemoryStore
from aegis.retrieval.sources import Dependency, Document, ServiceGraph, VectorIndex

DEMO_TENANT = "default"

RUNBOOKS = [
    Document(
        doc_id="RB-DB-POOL",
        title="Database connection pool exhaustion",
        content=(
            "Symptoms: database connection timeout errors, 'connection pool exhausted' "
            "log entries, HTTP 500 responses and rising latency.\n"
            "Checks: compare active connections with the configured pool size; review "
            "recent deployments that changed pool or timeout settings.\n"
            "Remediation: roll back a deployment that reduced the pool size, or raise "
            "the pool limit after confirming database capacity."
        ),
    ),
    Document(
        doc_id="RB-HTTP-5XX",
        title="Elevated HTTP 5xx error rate",
        content=(
            "Symptoms: error rate above 5%, failing requests, degraded health status.\n"
            "Checks: correlate errors with deployments, dependency health and logs.\n"
            "Remediation: roll back the latest deployment if errors started after it."
        ),
    ),
    Document(
        doc_id="RB-ROLLBACK",
        title="Safe deployment rollback procedure",
        content=(
            "Confirm the previous version is healthy, obtain approval from an incident "
            "approver, roll back one service at a time and verify health afterwards."
        ),
    ),
    Document(
        doc_id="RB-CACHE-LATENCY",
        title="Profile cache latency",
        content=(
            "Symptoms: slow responses from the profile cache and intermittent request "
            "failures. Checks: cache hit ratio, eviction rate and memory pressure."
        ),
        service_name="user-service",
    ),
]

SERVICE_DEPENDENCIES = {
    "payment-service": [
        Dependency(
            target="payments-db",
            relation="depends on",
            description="PostgreSQL database accessed through a connection pool (max 20 connections).",
        ),
        Dependency(
            target="fraud-check-service",
            relation="calls",
            description="Synchronous fraud scoring call on every payment request.",
        ),
    ],
    "user-service": [
        Dependency(
            target="profile-cache",
            relation="depends on",
            description="Redis cache storing user profiles with a 5 minute TTL.",
        ),
    ],
}

HISTORICAL_INCIDENTS = [
    IncidentMemory(
        tenant_id=DEMO_TENANT,
        incident_id="INC-3907",
        service_name="payment-service",
        symptoms=["Database connection timeout", "Connection pool exhausted"],
        root_cause="Deployment reduced the database connection pool size",
        evidence=["Pool utilisation at 100%", "Errors started after deployment"],
        remediation=["Rolled back deployment"],
        outcome="Resolved after rollback",
        resolved_at=datetime(2026, 9, 14, tzinfo=timezone.utc),
    ),
]


def demo_runbook_index() -> VectorIndex:
    return VectorIndex(RUNBOOKS)


def demo_service_graph() -> ServiceGraph:
    return ServiceGraph(edges=SERVICE_DEPENDENCIES)


def seed_demo_memory(store: IncidentMemoryStore) -> None:
    for memory in HISTORICAL_INCIDENTS:
        if store.get(memory.tenant_id, memory.incident_id) is None:
            store.save(memory)
