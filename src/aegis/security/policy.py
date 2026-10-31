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
