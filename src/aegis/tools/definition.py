from collections.abc import Callable
from dataclasses import dataclass
from typing import Any, Literal

from pydantic import BaseModel

RiskLevel = Literal["low", "medium", "high"]


@dataclass(frozen=True)
class ToolDefinition:
    name: str
    description: str
    function: Callable[..., dict[str, Any]]
    argument_model: type[BaseModel]
    risk: RiskLevel = "low"

