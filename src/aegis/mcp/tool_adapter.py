from dataclasses import dataclass
from typing import Any


@dataclass
class MCPToolDefinition:

    name: str

    server_name: str

    remote_tool_name: str

    description: str

    input_schema: dict[str, Any]