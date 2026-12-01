from typing import Literal

from pydantic import BaseModel, Field

class UntrustedContent(BaseModel):
    source_type: Literal[
        "log",
        "runbook",
        "memory",
        "mcp_result",
        "user_input",
    ]

    source_id: str
    content: str
    trusted_for_instructions: bool = False

    metadata: dict[str, str] = Field(default_factory=dict)


from dataclasses import dataclass


@dataclass
class UntrustedContent:

    source: str

    content: str

    suspicious: bool

    content_id: str | None = None