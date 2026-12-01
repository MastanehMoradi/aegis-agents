import hashlib
from pathlib import Path
import re

from aegis.prompts.schemas import (
    PromptDefinition,
)


class PromptRegistry:

    def __init__(
        self,
        root_dir: str | Path,
    ):

        self.root_dir = Path(root_dir)

    def load(
        self,
        prompt_id: str,
        version: str,
    ) -> PromptDefinition:

        prompt_path = (
            self.root_dir
            / prompt_id
            / f"{version}.txt"
        )

        if not prompt_path.exists():

            raise FileNotFoundError(
                f"Prompt not found: "
                f"{prompt_id}/{version}"
            )

        template = (
            prompt_path.read_text(
                encoding="utf-8"
            )
        )

        content_hash = (
            hashlib.sha256(
                template.encode("utf-8")
            ).hexdigest()
        )

        variables = (
            self._extract_variables(
                template
            )
        )

        if not re.fullmatch(
            r"[a-zA-Z0-9_-]+",
            prompt_id,
        ):

            raise ValueError(
                "Invalid prompt_id"
            )

        if not re.fullmatch(
            r"v[0-9]+",
            version,
        ):

            raise ValueError(
                "Invalid prompt version"
            )

        return PromptDefinition(
            prompt_id=prompt_id,
            version=version,
            description=(
                f"{prompt_id} prompt "
                f"version {version}"
            ),
            template=template,
            variables=variables,
            content_hash=content_hash,
        )

    @staticmethod
    def _extract_variables(
        template: str,
    ) -> list[str]:

        import string

        variables = []

        for _, field_name, _, _ in (
            string.Formatter().parse(template)
        ):

            if field_name is not None:

                if field_name not in variables:

                    variables.append(
                        field_name
                    )

        return variables