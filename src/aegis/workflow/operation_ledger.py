from typing import Any, Literal

from pydantic import BaseModel, Field


OperationStatus = Literal[
    "executing",
    "succeeded",
    "failed",
    "unknown",
]


class OperationRecord(BaseModel):
    idempotency_key: str
    workflow_id: str
    approval_id: str
    tool_name: str

    arguments_hash: str

    status: OperationStatus = "executing"

    result: dict[str, Any] | None = None
    error: str | None = None