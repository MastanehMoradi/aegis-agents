from aegis.prompts.schemas import (
    PromptDefinition,
)


class PromptRenderer:

    def render(
        self,
        prompt: PromptDefinition,
        values: dict[str, str],
    ) -> str:

        required_variables = set(
            prompt.variables
        )

        provided_variables = set(
            values.keys()
        )

        missing = (
            required_variables
            - provided_variables
        )

        unexpected = (
            provided_variables
            - required_variables
        )

        if missing:

            raise ValueError(
                f"Missing prompt variables: "
                f"{sorted(missing)}"
            )

        if unexpected:

            raise ValueError(
                f"Unexpected prompt variables: "
                f"{sorted(unexpected)}"
            )

        return prompt.template.format(
            **values
        )