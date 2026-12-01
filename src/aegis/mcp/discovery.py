from aegis.mcp.tool_adapter import MCPToolDefinition


class MCPToolDiscovery:

    def __init__(
        self,
        connection_manager,
        tool_registry,
    ):

        self.connection_manager = connection_manager
        self.tool_registry = tool_registry

    async def discover(self, server_name: str):

        client = self.connection_manager.get_client(
            server_name
        )

        result = await client.list_tools()

        for remote_tool in result:

            definition = MCPToolDefinition(
                name=(
                    f"{server_name}__{remote_tool.name}"
                ),
                server_name=server_name,
                remote_tool_name=remote_tool.name,
                description=remote_tool.description or "",
                input_schema=remote_tool.input_schema,
            )

            self.tool_registry.register(
                definition.name,
                definition,
            )