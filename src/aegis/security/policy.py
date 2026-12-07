"""Deterministic tool authorization, configured in config/tool_security.yaml."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

RiskLevel = Literal["low", "medium", "high", "critical"]


class ToolSecurityRule(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    risk: RiskLevel
    allowed: bool = True
    requires_approval: bool = False
    allowed_roles: frozenset[str] = frozenset()
    timeout_seconds: float = Field(default=30.0, gt=0)
    max_output_chars: int = Field(default=10_000, gt=0)


class ToolSecurityConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    approver_roles: frozenset[str] = frozenset({"incident_approver"})
    tools: dict[str, ToolSecurityRule] = Field(default_factory=dict)


class SecurityDecision(BaseModel):
    allowed: bool
    requires_approval: bool
    risk: RiskLevel
    reason: str


class ToolSecurityPolicy:
    """Fails closed: tools without an explicit rule are denied."""

    def __init__(self, config: ToolSecurityConfig):
        self.config = config

    @property
    def approver_roles(self) -> frozenset[str]:
        return self.config.approver_roles

    def rule_for(self, tool_name: str) -> ToolSecurityRule | None:
        return self.config.tools.get(tool_name)

    def evaluate(self, tool_name: str, roles: frozenset[str]) -> SecurityDecision:
        rule = self.rule_for(tool_name)

        if rule is None:
            return SecurityDecision(
                allowed=False,
                requires_approval=False,
                risk="critical",
                reason=f"Tool '{tool_name}' has no security rule",
            )

        if not rule.allowed:
            return SecurityDecision(
                allowed=False,
                requires_approval=rule.requires_approval,
                risk=rule.risk,
                reason=f"Tool '{tool_name}' is disabled",
            )

        if rule.allowed_roles and not rule.allowed_roles & roles:
            return SecurityDecision(
                allowed=False,
                requires_approval=rule.requires_approval,
                risk=rule.risk,
                reason=(
                    f"Tool '{tool_name}' requires one of roles "
                    f"{sorted(rule.allowed_roles)}"
                ),
            )

        return SecurityDecision(
            allowed=True,
            requires_approval=rule.requires_approval,
            risk=rule.risk,
            reason="Permitted by policy",
        )
