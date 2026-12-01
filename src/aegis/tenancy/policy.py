from aegis.tenancy.context import TenantContext


class TenantAuthorizationError(Exception):
    pass


class TenantToolPolicy:

    REQUIRED_ROLES = {
        "get_service_metrics": "incident_operator",
        "search_logs": "incident_operator",
        "restart_service": "incident_admin",
        "rollback_deployment": "incident_admin",
    }

    def authorize(
        self,
        tenant: TenantContext,
        tool_name: str,
    ) -> None:

        required_role = self.REQUIRED_ROLES.get(tool_name)

        if required_role is None:
            raise TenantAuthorizationError(
                f"Tool not allowed: {tool_name}"
            )

        if required_role not in tenant.roles:
            raise TenantAuthorizationError(
                f"Missing role: {required_role}"
            )