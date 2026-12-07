from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import Any, Literal

from pydantic import BaseModel, ValidationError

ToolSource = Literal["builtin", "mcp"]

_JSON_TYPES: dict[str, tuple[type, ...]] = {
    "string": (str,),
    "integer": (int,),
    "number": (int, float),
    "boolean": (bool,),
    "object": (dict,),
    "array": (list,),
}


class ToolValidationError(ValueError):
    pass


@dataclass(frozen=True)
class ToolDefinition:
    name: str
    description: str
    handler: Callable[..., Any | Awaitable[Any]]
    argument_model: type[BaseModel] | None = None
    # JSON schema for tools discovered at runtime (MCP).
    input_schema: dict[str, Any] | None = None
    source: ToolSource = "builtin"
    read_only: bool = True
    # When true the handler receives the trusted ExecutionContext as `context`.
    needs_context: bool = False

    def json_schema(self) -> dict[str, Any]:
        if self.argument_model is not None:
            return self.argument_model.model_json_schema()
        return self.input_schema or {"type": "object", "properties": {}}

    def validate(self, arguments: dict[str, Any]) -> dict[str, Any]:
        if not isinstance(arguments, dict):
            raise ToolValidationError("Tool arguments must be an object")

        if self.argument_model is not None:
            try:
                return self.argument_model.model_validate(arguments).model_dump()
            except ValidationError as exc:
                raise ToolValidationError(
                    f"Invalid arguments for '{self.name}': {exc.errors(include_url=False)}"
                ) from exc

        return _validate_json_schema(self.name, self.json_schema(), arguments)


def _validate_json_schema(
    tool_name: str,
    schema: dict[str, Any],
    arguments: dict[str, Any],
) -> dict[str, Any]:
    """Minimal top-level JSON-schema check for remote (MCP) tools."""
    properties: dict[str, Any] = schema.get("properties", {})

    missing = set(schema.get("required", [])) - arguments.keys()
    if missing:
        raise ToolValidationError(f"Missing arguments for '{tool_name}': {sorted(missing)}")

    unexpected = arguments.keys() - properties.keys()
    if unexpected and schema.get("additionalProperties") is not True:
        raise ToolValidationError(
            f"Unexpected arguments for '{tool_name}': {sorted(unexpected)}"
        )

    for key, value in arguments.items():
        expected = _JSON_TYPES.get(properties.get(key, {}).get("type"))
        if expected and (not isinstance(value, expected) or (
            isinstance(value, bool) and bool not in expected
        )):
            raise ToolValidationError(
                f"Argument '{key}' for '{tool_name}' has an invalid type"
            )

    return dict(arguments)
