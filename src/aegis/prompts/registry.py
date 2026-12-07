"""Versioned prompt templates stored as prompts/<prompt_id>/<version>.txt."""

import hashlib
import re
import string
from pathlib import Path

from pydantic import BaseModel, ConfigDict

_PROMPT_ID = re.compile(r"[a-zA-Z0-9_-]+")
_VERSION = re.compile(r"v[0-9]+")


class PromptDefinition(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    prompt_id: str
    version: str
    template: str
    variables: list[str]
    # Recorded with evaluation experiments to tie results to exact prompt text.
    content_hash: str


class PromptRegistry:

    def __init__(self, root_dir: str | Path):
        self.root_dir = Path(root_dir)

    def load(self, prompt_id: str, version: str) -> PromptDefinition:
        # Validate before building a path to prevent directory traversal.
        if not _PROMPT_ID.fullmatch(prompt_id):
            raise ValueError(f"Invalid prompt_id: {prompt_id!r}")
        if not _VERSION.fullmatch(version):
            raise ValueError(f"Invalid prompt version: {version!r}")

        path = self.root_dir / prompt_id / f"{version}.txt"
        if not path.exists():
            raise FileNotFoundError(f"Prompt not found: {prompt_id}/{version}")

        template = path.read_text(encoding="utf-8")

        return PromptDefinition(
            prompt_id=prompt_id,
            version=version,
            template=template,
            variables=_extract_variables(template),
            content_hash=hashlib.sha256(template.encode("utf-8")).hexdigest(),
        )


def _extract_variables(template: str) -> list[str]:
    variables: list[str] = []
    for _, field_name, _, _ in string.Formatter().parse(template):
        if field_name and field_name not in variables:
            variables.append(field_name)
    return variables


def render_prompt(prompt: PromptDefinition, values: dict[str, str] | None = None) -> str:
    values = values or {}
    missing = set(prompt.variables) - values.keys()
    unexpected = values.keys() - set(prompt.variables)

    if missing:
        raise ValueError(f"Missing prompt variables: {sorted(missing)}")
    if unexpected:
        raise ValueError(f"Unexpected prompt variables: {sorted(unexpected)}")

    return prompt.template.format(**values)
