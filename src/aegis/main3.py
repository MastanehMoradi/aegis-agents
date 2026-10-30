from src.aegis.tools.registry import create_default_registry


def main() -> None:
    registry = create_default_registry()

    print("Available tools:")
    print(registry.list_tools())

    print()

    incident = registry.execute(
        "get_incident",
        incident_id="INC-4821",
    )

    print("Incident:")
    print(incident)

    print()

    health = registry.execute(
        "get_service_health",
        service_name="payment-service",
    )

    print("Health:")
    print(health)


if __name__ == "__main__":
    main()