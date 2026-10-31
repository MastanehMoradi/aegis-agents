from typing import Any

# Mock monitoring data; replace with real observability backends.
_SERVICE_HEALTH: dict[str, dict[str, Any]] = {
    "payment-service": {
        "service": "payment-service",
        "status": "degraded",
        "error_rate": 0.37,
        "cpu_percent": 62,
        "memory_percent": 71,
    },
    "user-service": {
        "service": "user-service",
        "status": "healthy",
        "error_rate": 0.02,
        "cpu_percent": 41,
        "memory_percent": 53,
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
}


def get_service_health(service_name: str) -> dict[str, Any]:
    health = _SERVICE_HEALTH.get(service_name)

    if health is None:
        raise ValueError(f"Service '{service_name}' was not found.")

    return health


def get_metrics(service_name: str) -> dict[str, Any]:
    health = get_service_health(service_name)

    return {
        "service": service_name,
        "requests_per_second": 1250,
        "error_rate": health["error_rate"],
        "latency_ms": 840,
    }


def search_logs(service_name: str, query: str) -> dict[str, Any]:
    terms = [term.strip().lower() for term in query.split(" OR ")]
    lines = _LOGS.get(service_name, [])

    return {
        "service": service_name,
        "query": query,
        "logs": [
            line for line in lines
            if any(term in line.lower() for term in terms)
        ],
    }
