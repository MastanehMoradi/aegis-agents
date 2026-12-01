from pydantic import BaseModel

from mcp.server import MCPServer


mcp = MCPServer(
    "Aegis Monitoring Server",
    instructions=(
        "Provides read-only service health information "
        "for incident investigations."
    ),
)


class ServiceHealth(BaseModel):
    service_name: str
    status: str
    error_rate: float
    cpu_usage: float
    active_instances: int


# Simulated monitoring data for this exercise.
SERVICE_HEALTH = {
    "payment-service": ServiceHealth(
        service_name="payment-service",
        status="degraded",
        error_rate=0.18,
        cpu_usage=0.92,
        active_instances=3,
    ),
    "notification-service": ServiceHealth(
        service_name="notification-service",
        status="healthy",
        error_rate=0.01,
        cpu_usage=0.35,
        active_instances=4,
    ),
}


@mcp.tool()
def get_service_health(service_name: str) -> ServiceHealth:
    """
    Retrieve current health information for a service.
    """

    health = SERVICE_HEALTH.get(service_name)

    if health is None:
        raise ValueError(
            f"Unknown service: {service_name}"
        )

    return health