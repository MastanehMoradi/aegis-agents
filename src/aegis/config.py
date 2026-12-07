"""Loads and validates the YAML files in config/."""

from pathlib import Path
from typing import Any

import yaml
from pydantic import BaseModel

from aegis.llm.config import ModelsConfig
from aegis.security.policy import ToolSecurityConfig
from aegis.tools.mcp import MCPServerConfig


def load_yaml(path: str | Path) -> dict[str, Any]:
    config_path = Path(path)
    if not config_path.exists():
        raise FileNotFoundError(f"Configuration not found: {config_path}")

    with config_path.open(encoding="utf-8") as file:
        return yaml.safe_load(file) or {}


def load_models_config(path: str | Path) -> ModelsConfig:
    return ModelsConfig.model_validate(load_yaml(path))


def load_tool_security_config(path: str | Path) -> ToolSecurityConfig:
    return ToolSecurityConfig.model_validate(load_yaml(path))


class MCPServersConfig(BaseModel):
    servers: dict[str, MCPServerConfig] = {}


def load_mcp_servers_config(path: str | Path) -> MCPServersConfig:
    return MCPServersConfig.model_validate(load_yaml(path))
