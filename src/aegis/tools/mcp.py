"""MCP integration: discover remote tools and expose them through the tool registry."""

import logging
from contextlib import AsyncExitStack
from typing import Any, Literal

from mcp import Client, StdioServerParameters
from pydantic import BaseModel, ConfigDict

from aegis.tools.definition import ToolDefinition
from aegis.tools.registry import ToolRegistry

logger = logging.getLogger(__name__)


class MCPServerConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    transport: Literal["streamable_http", "stdio"]
    url: str | None = None
    command: str | None = None
    args: list[str] = []
    enabled: bool = True

    def target(self) -> str | StdioServerParameters:
        if self.transport == "streamable_http":
            if not self.url:
                raise ValueError("streamable_http MCP servers require 'url'")
            return self.url

        if not self.command:
            raise ValueError("stdio MCP servers require 'command'")
        return StdioServerParameters(command=self.command, args=self.args)


class MCPToolError(RuntimeError):
    """The remote tool ran and reported an error."""


class MCPTransportError(ConnectionError):
    """The MCP server could not be reached; retried and counted by the circuit breaker."""


class MCPToolProvider:
    """Owns MCP client sessions. Tools are registered as '<server>__<tool>'."""

    def __init__(self, registry: ToolRegistry):
        self.registry = registry
        self._stack = AsyncExitStack()
        self._clients: dict[str, Client] = {}

    async def connect(self, server_name: str, target: Any) -> list[str]:
        """`target` is a URL, StdioServerParameters, or an in-process MCPServer."""
        client = await self._stack.enter_async_context(Client(target))
        self._clients[server_name] = client

        listed = await client.list_tools()
        registered = []

        for remote in listed.tools:
            annotations = remote.annotations
            tool = ToolDefinition(
                name=f"{server_name}__{remote.name}",
                description=remote.description or "",
                handler=self._make_handler(client, remote.name),
                input_schema=remote.input_schema,
                source="mcp",
                read_only=bool(annotations and annotations.read_only_hint),
            )
            self.registry.register(tool)
            registered.append(tool.name)

        logger.info("mcp_connected", extra={"server": server_name, "tools": registered})
        return registered

    async def connect_all(self, servers: dict[str, MCPServerConfig]) -> None:
        for server_name, config in servers.items():
            if not config.enabled:
                continue
            try:
                await self.connect(server_name, config.target())
            except Exception:
                # A broken optional integration must not prevent startup.
                logger.exception("mcp_connect_failed", extra={"server": server_name})

    async def aclose(self) -> None:
        await self._stack.aclose()
        self._clients.clear()

    @staticmethod
    def _make_handler(client: Client, remote_name: str):
        async def call_remote_tool(**arguments: Any) -> Any:
            try:
                result = await client.call_tool(remote_name, arguments)
            except Exception as exc:
                raise MCPTransportError(f"MCP call '{remote_name}' failed: {exc}") from exc

            text = [
                block.text
                for block in result.content
                if getattr(block, "type", None) == "text"
            ]

            if result.is_error:
                raise MCPToolError("; ".join(text) or f"MCP tool '{remote_name}' failed")

            if result.structured_content is not None:
                return result.structured_content
            return "\n".join(text)

        return call_remote_tool
