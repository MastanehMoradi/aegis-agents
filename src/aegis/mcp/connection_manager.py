from mcp import Client


# MCPConnectionManager
#         |
#         v
# MCPToolDiscovery
#         |
#         v
# MCP Server: list_tools()
#         |
#         v
# MCPToolDefinition
#         |
#         v
# Aegis ToolRegistry


class MCPConnectionManager:

    def __init__(self):
        self.clients = {}
        self.context_managers = {}

    async def connect(
        self,
        server_name: str,
        server_url: str,
    ):

        client_context = Client(server_url)

        client = await client_context.__aenter__()

        self.clients[server_name] = client
        self.context_managers[server_name] = client_context

        return client

    async def disconnect(self, server_name: str):

        context = self.context_managers.pop(
            server_name,
            None,
        )

        if context is not None:
            await context.__aexit__(None, None, None)

        self.clients.pop(server_name, None)

    async def disconnect_all(self):

        for server_name in list(self.clients):
            await self.disconnect(server_name)

    def get_client(self, server_name: str):

        client = self.clients.get(server_name)

        if client is None:
            raise ValueError(
                f"MCP server not connected: {server_name}"
            )

        return client


    async def read_resource(
        self,
        server_name: str,
        uri: str,
    ):

        client = self.get_client(server_name)

        result = await client.read_resource(uri)

        return result


    async def get_prompt(
        self,
        server_name: str,
        prompt_name: str,
        arguments: dict,
    ):

        client = self.get_client(server_name)

        return await client.get_prompt(
            prompt_name,
            arguments,
        )