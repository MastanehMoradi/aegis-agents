
from src.aegis.memory.models import IncidentMemory
from src.aegis.memory.repository import (
    IncidentMemoryRepository,
)


def main() -> None:
    repository = IncidentMemoryRepository()

    previous_incident = IncidentMemory(
        incident_id="INC-2001",
        service_name="payment-service",
        symptoms=[
            "HTTP 500 errors",
            "High payment latency",
        ],
        evidence=[
            "Database connection pool exhausted",
            "Connection acquisition timeout",
        ],
        suspected_root_cause=(
            "A recent deployment may have reduced "
            "the effective database connection capacity."
        ),
        resolution=(
            "Rolled back the deployment after approval."
        ),
        outcome="successful",
    )

    repository.save(previous_incident)
    print("Saved incident memory.")

    # Simulate a later investigation.
    previous = repository.get("INC-2001")
    print("\nRetrieved by ID:")
    print(
        previous.model_dump_json(indent=2)
        if previous
        else "Not found"
    )

    similar_service_incidents = (
        repository.find_by_service("payment-service")
    )

    print("\nHistorical incidents for payment-service:")
    for incident in similar_service_incidents:
        print(
            incident.incident_id,
            incident.suspected_root_cause,
            incident.outcome,
        )


if __name__ == "__main__":
    main()
