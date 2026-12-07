"""Example read-only MCP server exposing monitoring data.

Run with `python -m aegis.mcp_servers.monitoring` (streamable HTTP on port 8001).
"""

from mcp.server import MCPServer
from mcp.types import ToolAnnotations
from pydantic import BaseModel

mcp = MCPServer(
    "Aegis Monitoring",
    instructions="Read-only service health information for incident investigations.",
)

_DEPLOYMENTS = {
    "payment-service": [
        {"version": "2.14.0", "deployed_at": "2026-11-30T21:04:00Z", "change": "Reduced DB pool size"},
        {"version": "2.13.2", "deployed_at": "2026-11-21T09:12:00Z", "change": "Dependency updates"},
    ],
    "user-service": [
        {"version": "5.2.1", "deployed_at": "2026-11-18T13:40:00Z", "change": "Cache TTL tuning"},
    ],
}


class DeploymentHistory(BaseModel):
    service_name: str
    deployments: list[dict[str, str]]


@mcp.tool(annotations=ToolAnnotations(read_only_hint=True))
def get_recent_deployments(service_name: str) -> DeploymentHistory:
    """Return the most recent deployments of a service."""
    return DeploymentHistory(
        service_name=service_name,
        deployments=_DEPLOYMENTS.get(service_name, []),
    )


if __name__ == "__main__":
    mcp.run(transport="streamable-http", port=8001)
