from typing import Literal

from pydantic import BaseModel


class AgentDecision(BaseModel):
    action: Literal[
        "investigate",
        "get_logs",
        "get_metrics",
        "rollback_deployment",
        "restart_service",
        "escalate",
        "finish",
    ]

    reason: str

    # target: str | None = None
    arguments: dict[str, Any] = Field(
        default_factory=dict
    )

    risk: Literal[
        "low",
        "medium",
        "high",
    ]