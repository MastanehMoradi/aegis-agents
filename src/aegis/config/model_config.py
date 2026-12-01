from pydantic import BaseModel, ConfigDict


class ModelTaskConfig(BaseModel):

    model_config = ConfigDict(
        extra="forbid"
    )

    provider: str

    model_name: str

    temperature: float = 0.0

    max_tokens: int = 2000

    timeout_seconds: int = 30

    prompt_id: str

    prompt_version: str


class ModelsConfig(BaseModel):

    model_config = ConfigDict(
        extra="forbid"
    )

    models: dict[str, ModelTaskConfig]