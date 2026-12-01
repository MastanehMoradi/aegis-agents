import anyio

from mcp import Client


MCP_SERVER_URL = "http://localhost:8000/mcp"


async def main():

    async with Client(MCP_SERVER_URL) as client:

        # Discover available tools
        tools_result = await client.list_tools()

        print("Available MCP tools:")

        for tool in tools_result.tools:
            print(f"\nName: {tool.name}")
            print(f"Description: {tool.description}")
            print(f"Input schema: {tool.input_schema}")

        # Invoke a tool
        result = await client.call_tool(
            "get_service_health",
            {
                "service_name": "payment-service"
            },
        )

        if result.is_error:
            raise RuntimeError(
                f"MCP tool failed: {result.content}"
            )

        print("\nMonitoring result:")
        print(result.structured_content)


if __name__ == "__main__":
    anyio.run(main)