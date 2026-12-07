"""Environment-driven runtime settings."""

import os
from dataclasses import dataclass, field
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]


def _env_flag(name: str, default: bool) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _env_path(name: str, default: Path) -> Path:
    value = os.getenv(name)
    return Path(value) if value else default


@dataclass(frozen=True)
class Settings:
    # Offline mode uses deterministic agents and never calls an LLM provider.
    offline: bool = False
    environment: str = "development"

    config_dir: Path = PROJECT_ROOT / "config"
    prompts_dir: Path = PROJECT_ROOT / "prompts"
    data_dir: Path = PROJECT_ROOT / "data"

    enable_mcp: bool = False
    seed_demo_data: bool = True

    console_telemetry: bool = False
    log_level: str = "INFO"

    max_tokens_per_run: int = 50_000
    max_cost_per_run_usd: float = 0.50

    api_keys: dict[str, str] = field(default_factory=dict, repr=False)

    @property
    def memory_db_path(self) -> Path:
        return self.data_dir / "incident_memory.db"

    @property
    def checkpoint_db_path(self) -> Path:
        return self.data_dir / "checkpoints.db"

    @classmethod
    def from_env(cls, **overrides) -> "Settings":
        values = {
            "offline": _env_flag("AEGIS_OFFLINE", False),
            "environment": os.getenv("AEGIS_ENVIRONMENT", "development"),
            "config_dir": _env_path("AEGIS_CONFIG_DIR", cls.config_dir),
            "prompts_dir": _env_path("AEGIS_PROMPTS_DIR", cls.prompts_dir),
            "data_dir": _env_path("AEGIS_DATA_DIR", cls.data_dir),
            "enable_mcp": _env_flag("AEGIS_ENABLE_MCP", False),
            "seed_demo_data": _env_flag("AEGIS_SEED_DEMO_DATA", True),
            "console_telemetry": _env_flag("AEGIS_CONSOLE_TELEMETRY", False),
            "log_level": os.getenv("AEGIS_LOG_LEVEL", "INFO"),
            "max_tokens_per_run": int(os.getenv("AEGIS_MAX_TOKENS_PER_RUN", "50000")),
            "max_cost_per_run_usd": float(os.getenv("AEGIS_MAX_COST_PER_RUN_USD", "0.50")),
            "api_keys": {
                provider: key
                for provider, env_var in API_KEY_ENV_VARS.items()
                if (key := os.getenv(env_var))
            },
        }
        values.update(overrides)
        return cls(**values)


API_KEY_ENV_VARS: dict[str, str] = {
    "openai": "OPENAI_API_KEY",
    "anthropic": "ANTHROPIC_API_KEY",
    "gemini": "GOOGLE_API_KEY",
}
