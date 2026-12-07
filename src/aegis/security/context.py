from pydantic import BaseModel, ConfigDict, Field


class ExecutionContext(BaseModel):
    """Trusted identity on whose behalf the workflow acts. Never derived from LLM output."""

    model_config = ConfigDict(frozen=True)

    tenant_id: str = Field(min_length=1)
    user_id: str = Field(min_length=1)
    roles: frozenset[str] = frozenset()
    incident_id: str | None = None
    trace_id: str | None = None
    approval_id: str | None = None
