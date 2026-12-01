from mcp import Client


async def main():

    async with Client(
        "http://localhost:8000/mcp"
    ) as client:

        # Discover server tools
        tools = await client.list_tools()

        print("Available tools:")

        for tool in tools:
            print(
                tool.name,
                tool.description,
                tool.input_schema,
            )

        # Execute an MCP tool
        result = await client.call_tool(
            "search_incident",
            {
                "incident_id": "INC-1001"
            },
        )

        print("Tool result:")

        print(result.structured_content)


if __name__ == "__main__":

    import asyncio

    asyncio.run(main())