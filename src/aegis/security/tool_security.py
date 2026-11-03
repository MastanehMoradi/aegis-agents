from typing import Literal

from pydantic import BaseModel


class ToolSecurityDecision(BaseModel):

    allowed: bool

    requires_approval: bool

    reason: str

    risk: Literal[
        "low",
        "medium",
        "high",
        "critical",
    ]