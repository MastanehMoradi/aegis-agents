from typing import Any

from aegis.observability import observe_operation


def get_service_health(
    service_name: str,
) -> dict[str, Any]:

    services = {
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

    health = services.get(service_name)

    if health is None:
        raise ValueError(
            f"Service '{service_name}' was not found."
        )

    return health


def search_logs(
    service_name: str,
    level: str,
) -> dict[str, Any]:

    return {
        "service": service_name,
        "level": level,
        "logs": [
            "Database connection timeout",
            "Connection pool exhausted",
            "Failed to process payment request",
        ],
    }


def get_metrics(
    service_name: str,
) -> dict[str, Any]:

    return {
        "service": service_name,
        "requests_per_second": 1250,
        "error_rate": 0.37,
        "latency_ms": 840,
    }