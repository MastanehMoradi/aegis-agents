from src.aegis.tools.definition import ToolDefinition


class ToolPolicy:
    APPROVAL_REQUIRED_RISKS = {"medium", "high"}

    def can_execute(
        self,
        tool,
        *,
        approval_granted: bool = False,
    ) -> bool:
        if tool.risk in self.APPROVAL_REQUIRED_RISKS:
            return approval_granted

        return True