"""Request identity.

Demo implementation that trusts X-Tenant-ID / X-User-ID / X-Roles headers.
Replace with real authentication (e.g. OIDC JWT validation) before exposing the API.
"""

from fastapi import Header, HTTPException, status

from aegis.security.context import ExecutionContext


def get_principal(
    x_tenant_id: str = Header(min_length=1, max_length=64),
    x_user_id: str = Header(min_length=1, max_length=128),
    x_roles: str = Header(default=""),
) -> ExecutionContext:
    roles = frozenset(role.strip() for role in x_roles.split(",") if role.strip())
    if not roles:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "No roles assigned")

    return ExecutionContext(tenant_id=x_tenant_id, user_id=x_user_id, roles=roles)
