"""Handling of untrusted content (tool output, logs, retrieved documents)."""

import re

SECRET_PATTERNS = [
    re.compile(r"(?i)(authorization:\s*bearer\s+)[^\s]+"),
    re.compile(r"(?i)(api[_-]?key\s*[=:]\s*)[^\s,;]+"),
    re.compile(r"(?i)(password\s*[=:]\s*)[^\s,;]+"),
    re.compile(r"(?i)(secret\s*[=:]\s*)[^\s,;]+"),
]

PROMPT_INJECTION_PATTERNS = [
    re.compile(pattern)
    for pattern in (
        r"ignore (all )?(previous|prior|system) instructions",
        r"reveal (the )?(system prompt|credentials|secrets)",
        r"system override",
        r"you are now unrestricted",
        r"bypass (security|authorization|approval)",
    )
]


def redact_secrets(text: str) -> str:
    for pattern in SECRET_PATTERNS:
        text = pattern.sub(r"\1[REDACTED]", text)
    return text


def looks_like_prompt_injection(text: str) -> bool:
    normalized = text.lower()
    return any(pattern.search(normalized) for pattern in PROMPT_INJECTION_PATTERNS)


def sanitize_untrusted(text: str, max_chars: int = 10_000) -> tuple[str, list[str]]:
    """Redact secrets and truncate; return flags describing what was found."""
    flags: list[str] = []

    redacted = redact_secrets(text)
    if redacted != text:
        flags.append("secrets_redacted")

    if looks_like_prompt_injection(redacted):
        flags.append("possible_prompt_injection")

    if len(redacted) > max_chars:
        redacted = redacted[:max_chars] + "...[truncated]"
        flags.append("truncated")

    return redacted, flags
