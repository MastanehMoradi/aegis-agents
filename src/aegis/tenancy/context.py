from pydantic import BaseModel, ConfigDict, Field


class TenantContext(BaseModel):
    model_config = ConfigDict(frozen=True)

    tenant_id: str = Field(min_length=1)
    user_id: str = Field(min_length=1)
    roles: frozenset[str] = frozenset()
    correlation_id: str | None = None