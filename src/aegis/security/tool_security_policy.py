from aegis.security.tool_security_config import (
    ToolSecurityConfig,
)


class ToolSecurityPolicy:

    def __init__(self, configs):

        self.configs = configs

    def get_config(self, tool_name: str):

        config = self.configs.get(tool_name)

        if config is None:
            raise PermissionError(
                f"Unknown or unapproved tool: {tool_name}"
            )

        return config

    def check_permission(
        self,
        tool_name: str,
        *,
        user_role: str,
    ):

        config = self.get_config(tool_name)

        if not config.allowed:

            raise PermissionError(
                f"Tool is disabled: {tool_name}"
            )

        if (
            config.allowed_roles
            and user_role not in config.allowed_roles
        ):

            raise PermissionError(
                f"Role {user_role} cannot use {tool_name}"
            )

        return config