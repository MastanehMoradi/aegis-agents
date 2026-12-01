class MCPToolExecutor:

    def __init__(
        self,
        connection_manager,
        tool_registry,
    ):

        self.connection_manager = connection_manager
        self.tool_registry = tool_registry

    async def execute(
        self,
        tool_name: str,
        arguments: dict,
    ):

        definition = self.tool_registry.get(
            tool_name
        )

        client = self.connection_manager.get_client(
            definition.server_name
        )

        result = await client.call_tool(
            definition.remote_tool_name,
            arguments,
        )

        if result.is_error:
            raise RuntimeError(
                f"MCP tool failed: {tool_name}"
            )

        return result.structured_content or result.content