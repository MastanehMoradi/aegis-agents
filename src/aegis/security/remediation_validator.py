def validate_remediation_target(
    service_name: str,
    allowed_services: set[str],
) -> None:

    if service_name not in allowed_services:
        raise PermissionError(
            f"Service is outside the permitted scope: "
            f"{service_name}"
        )