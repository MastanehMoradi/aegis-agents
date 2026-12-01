import re

# redaction should happen before:
# - LLM calls.
# - External MCP calls, where applicable.
# - Logging prompts and model responses.
# - Persisting sensitive content in memory or traces.


SECRET_PATTERNS = [
    re.compile(
        r"(?i)(authorization:\s*bearer\s+)[^\s]+"
    ),
    re.compile(
        r"(?i)(api[_-]?key\s*[=:]\s*)[^\s,;]+"
    ),
    re.compile(
        r"(?i)(password\s*[=:]\s*)[^\s,;]+"
    ),
]

def redact_secrets(text: str) -> str:

    redacted = text

    for pattern in SECRET_PATTERNS:
        redacted = pattern.sub(
            r"\1[REDACTED]",
            redacted,
        )

    return redacted