from typing import Any


def get_incident(incident_id: str) -> dict[str, Any]:
    """
    Retrieve information about an incident.

    This is currently a mock implementation.
    Later this will call a real service/API/database.
    """

    incidents = {
        "INC-4821": {
            "id": "INC-4821",
            "service": "payment-service",
            "severity": "high",
            "status": "investigating",
            "description": (
                "Payment service is returning HTTP 500 errors."
            ),
        },
        "INC-1001": {
            "id": "INC-1001",
            "service": "user-service",
            "severity": "medium",
            "status": "investigating",
            "description": (
                "User profile requests are intermittently failing."
            ),
        },
    }

    incident = incidents.get(incident_id)

    if incident is None:
        raise ValueError(
            f"Incident '{incident_id}' was not found."
        )

    return incident