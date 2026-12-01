import json

from langchain_core.messages import ToolMessage
from pydantic import ValidationError

from aegis.tenancy.policy import TenantAuthorizationError

# Denied or invalid calls are reported back to the model instead of crashing.
RECOVERABLE_TOOL_ERRORS = (
    PermissionError,
    TenantAuthorizationError,
    ValidationError,
    ValueError,
)


class ExecuteToolsNode:

    def __init__(self, secure_executor):
        self.secure_executor = secure_executor

    async def execute(self, state):

        response = state["llm_response"]

        results = []
        tool_messages = []

        for tool_call in response.tool_calls:

            try:
                result = self.secure_executor.execute(
                    tool_name=tool_call.name,
                    arguments=tool_call.arguments,
                    authenticated_role=state["authenticated_role"],
                    tenant=state["tenant_context"],
                )
            except RECOVERABLE_TOOL_ERRORS as exc:
                result = {"error": str(exc)}

            results.append({
                "tool_call_id": tool_call.id,
                "tool_name": tool_call.name,
                "result": result,
            })

            tool_messages.append(
                ToolMessage(
                    content=json.dumps(result, default=str),
                    tool_call_id=tool_call.id,
                )
            )

        return {
            "tool_results": results,
            "messages": [*state["messages"], *tool_messages],
            "tool_iteration": (
                state.get("tool_iteration", 0) + 1
            ),
        }