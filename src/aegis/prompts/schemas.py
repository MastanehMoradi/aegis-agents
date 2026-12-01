from pydantic import BaseModel, ConfigDict


class PromptDefinition(BaseModel):

    model_config = ConfigDict(
        extra="forbid"
    )

    prompt_id: str

    version: str

    description: str

    template: str

    variables: list[str]

    content_hash: str