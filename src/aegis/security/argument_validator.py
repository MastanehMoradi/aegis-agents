import re


class ToolArgumentValidator:

    SERVICE_NAME_PATTERN = re.compile(
        r"^[a-z][a-z0-9-]{1,62}$"
    )

    def validate_service_name(
        self,
        service_name: str,
    ) -> None:

        if not self.SERVICE_NAME_PATTERN.fullmatch(
            service_name
        ):
            raise ValueError(
                "Invalid service name."
            )

    SENSITIVE_PATTERNS = [
        r"(?i)(api[_-]?key\s*[=:]\s*)[^\s,]+",
        r"(?i)(password\s*[=:]\s*)[^\s,]+",
        r"(?i)(secret\s*[=:]\s*)[^\s,]+",
        r"(?i)(authorization\s*:\s*bearer\s+)[^\s]+",
    ]


    def redact_sensitive_data(
        self,
        text: str,
    ) -> str:

        for pattern in self.SENSITIVE_PATTERNS:

            text = re.sub(
                pattern,
                r"\1[REDACTED]",
                text,
            )

        return text