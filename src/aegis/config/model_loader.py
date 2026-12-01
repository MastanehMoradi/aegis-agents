from pathlib import Path

import yaml

from aegis.config.model_config import (
    ModelsConfig,
)


def load_models_config(
    path: str | Path,
) -> ModelsConfig:

    config_path = Path(path)

    if not config_path.exists():

        raise FileNotFoundError(
            f"Model configuration not found: "
            f"{config_path}"
        )

    with config_path.open(
        "r",
        encoding="utf-8",
    ) as file:

        raw_config = yaml.safe_load(file)

    return ModelsConfig.model_validate(
        raw_config
    )