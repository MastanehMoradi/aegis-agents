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
    Document(
        doc_id="RB-MEMORY-OOM",
        title="Memory exhaustion and out-of-memory kills",
        content=(
            "Symptoms: OutOfMemoryError, heap space errors, containers OOMKilled and "
            "restarting, memory utilisation near 100%, rising latency.\n"
            "Checks: compare memory usage with limits; look for leaks introduced by the "
            "latest deployment.\n"
            "Remediation: restart the service to restore capacity after approval, then roll "
            "back or fix the leaking release."
        ),
    ),
    Document(
        doc_id="RB-UPSTREAM-DEPENDENCY",
        title="Upstream dependency failure",
        content=(
            "Symptoms: upstream request timeout, upstream HTTP 503 responses, failures "
            "limited to calls to a dependency while the service itself is healthy.\n"
            "Checks: dependency health and status page; circuit breaker state.\n"
            "Remediation: do not restart or roll back the calling service; escalate to the "
            "team that owns the dependency and enable graceful degradation."
        ),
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
    "checkout-service": [
        Dependency(
            target="checkout-db",
            relation="depends on",
            description="PostgreSQL database accessed through a connection pool (max 20 connections).",
        ),
    ],
    "order-service": [
        Dependency(
            target="orders-queue",
            relation="consumes",
            description="Kafka topic with order events processed in memory-buffered batches.",
        ),
    ],
    "inventory-service": [
        Dependency(
            target="warehouse-api",
            relation="calls",
            description="External warehouse API providing stock levels; 5 second request timeout.",
        ),
    ],
    "auth-service": [
        Dependency(
            target="auth-db",
            relation="depends on",
            description="PostgreSQL session database accessed through a connection pool (max 50 connections).",
        ),
    ],
    "notification-service": [
        Dependency(
            target="smtp-relay",
            relation="calls",
            description="Third-party SMTP relay used to deliver email notifications.",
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
    IncidentMemory(
        tenant_id=DEMO_TENANT,
        incident_id="INC-2210",
        service_name="order-service",
        symptoms=["OutOfMemoryError Java heap space", "Containers OOMKilled"],
        root_cause="Memory leak in order batch processing introduced by a release",
        evidence=["Heap usage grew linearly after deployment", "OOMKilled restarts every 20 minutes"],
        remediation=["Restarted service", "Rolled back leaking release"],
        outcome="Resolved after restart and rollback",
        resolved_at=datetime(2026, 7, 2, tzinfo=timezone.utc),
    ),
    IncidentMemory(
        tenant_id=DEMO_TENANT,
        incident_id="INC-2650",
        service_name="inventory-service",
        symptoms=["Upstream warehouse-api request timeout", "Upstream returned HTTP 503"],
        root_cause="Warehouse API provider outage",
        evidence=["Provider status page reported an outage", "Only warehouse calls failed"],
        remediation=["Escalated to provider", "Served cached stock levels"],
        outcome="Resolved by provider",
        resolved_at=datetime(2026, 8, 21, tzinfo=timezone.utc),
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
