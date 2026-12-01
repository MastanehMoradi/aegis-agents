from mcp.server import MCPServer

mcp = MCPServer("Aegis Incident Monitoring")


# ----------------------------
# TOOL 1: Search incidents
# ----------------------------

@mcp.tool()
async def search_incident(
    incident_id: str,
) -> dict:
    """
    Search for a traffic monitoring incident.
    """

    incidents = {
        "INC-1001": {
            "incident_id": "INC-1001",
            "status": "open",
            "severity": "high",
            "description": "Traffic sensor stopped reporting",
        },
        "INC-1002": {
            "incident_id": "INC-1002",
            "status": "resolved",
            "severity": "medium",
            "description": "Temporary network interruption",
        },
    }

    return incidents.get(
        incident_id,
        {"error": "Incident not found"},
    )


# ----------------------------
# TOOL 2: Get service health
# ----------------------------

@mcp.tool()
async def get_service_health(
    service_name: str,
) -> dict:
    """
    Retrieve the health status of a monitoring service.
    """

    return {
        "service": service_name,
        "status": "degraded",
        "cpu_usage": 92,
        "error_rate": 0.18,
    }


# ----------------------------
# RESOURCE: Incident runbook
# ----------------------------

@mcp.resource("runbook://sensor-failure")
def sensor_failure_runbook() -> str:
    """
    Retrieve the sensor failure troubleshooting runbook.
    """

    return """
    Sensor Failure Runbook

    1. Check sensor connectivity.
    2. Inspect recent communication logs.
    3. Validate sensor power.
    4. Check network availability.
    5. Escalate if the sensor remains unavailable.
    """


# ----------------------------
# PROMPT: Incident analysis
# ----------------------------

@mcp.prompt()
def analyze_incident(
    incident_id: str,
) -> str:
    """
    Generate a prompt for incident investigation.
    """

    return f"""
    Investigate traffic incident {incident_id}.

    Identify:
    - Possible root cause
    - Severity
    - Relevant evidence
    - Recommended actions
    """


if __name__ == "__main__":
    mcp.run()