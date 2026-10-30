from collections.abc import Callable
from typing import Any

from pydantic import BaseModel


class ToolDefinition:

    def __init__(
        self,
        name: str,
        description: str,
        function: Callable[..., dict[str, Any]],
        argument_model: type[BaseModel],
        risk: str,
    ) -> None:

        self.name = name
        self.description = description
        self.function = function
        self.argument_model = argument_model
        self.risk = risk

    def to_openai_tool(self) -> dict[str, Any]:
        return {
            "type": "function",
            "name": self.name,
            "description": self.description,
            "parameters": self.argument_model.model_json_schema(),
            "strict": True,
        }