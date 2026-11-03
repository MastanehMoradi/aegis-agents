from aegis.security.tool_security import ToolSecurityDecision
from aegis.tools.definition import ToolDefinition


class ToolPolicy:
    APPROVAL_REQUIRED_RISKS = frozenset({"medium", "high"})

    def requires_approval(self, tool: ToolDefinition) -> bool:
        return tool.risk in self.APPROVAL_REQUIRED_RISKS

    def can_execute(
        self,
        tool: ToolDefinition,
        *,
        approval_granted: bool = False,
    ) -> bool:
        return approval_granted or not self.requires_approval(tool)



class ToolSecurityPolicy:

    def __init__(self):

        self.allowed_tools = {
            "get_incident",
            "get_service_health",
            "get_service_logs",
            "search_runbooks",
            "search_incident_memory",
        }

        self.approval_required_tools = {
            "restart_service",
            "rollback_deployment",
            "scale_service",
        }

    def evaluate(
        self,
        tool_name: str,
        user_role: str,
    ) -> ToolSecurityDecision:

        if tool_name in self.allowed_tools:

            return ToolSecurityDecision(
                allowed=True,
                requires_approval=False,
                reason="Read-only tool permitted.",
                risk="low",
            )

        if tool_name in self.approval_required_tools:

            if user_role != "operator":
                return ToolSecurityDecision(
                    allowed=False,
                    requires_approval=False,
                    reason="Operator role required.",
                    risk="high",
                )

            return ToolSecurityDecision(
                allowed=True,
                requires_approval=True,
                reason="Human approval required.",
                risk="high",
            )

        return ToolSecurityDecision(
            allowed=False,
            requires_approval=False,
            reason="Tool is not in the allowlist.",
            risk="critical",
        )
