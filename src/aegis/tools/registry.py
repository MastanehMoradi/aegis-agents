"""Tool registry: the single catalogue of built-in and MCP tools."""

from aegis.tools.definition import ToolDefinition


class UnknownToolError(LookupError):
    pass


class ToolRegistry:

    def __init__(self) -> None:
        self._tools: dict[str, ToolDefinition] = {}

    def register(self, tool: ToolDefinition) -> None:
        if tool.name in self._tools:
            raise ValueError(f"Tool '{tool.name}' is already registered")
        self._tools[tool.name] = tool

    def get(self, name: str) -> ToolDefinition:
        try:
            return self._tools[name]
        except KeyError:
            raise UnknownToolError(f"Tool '{name}' is not registered") from None

    def has(self, name: str) -> bool:
        return name in self._tools

    def list(self) -> list[ToolDefinition]:
        return list(self._tools.values())

    def describe(self) -> list[dict]:
        """Catalogue entries safe to show to an LLM (name, description, schema)."""
        return [
            {
                "name": tool.name,
                "description": tool.description,
                "read_only": tool.read_only,
                "parameters": tool.json_schema(),
            }
            for tool in self._tools.values()
        ]
