from dataclasses import dataclass

from aegis.security.risk import ToolRiskLevel


@dataclass(frozen=True)
class ToolSecurityConfig:

    risk_level: ToolRiskLevel

    requires_approval: bool

    allowed: bool

    allowed_roles: tuple[str, ...] = ()

    max_execution_seconds: int = 30

    max_output_chars: int = 10000