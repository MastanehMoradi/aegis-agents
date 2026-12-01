from pydantic import BaseModel, ValidationError


class ToolInputValidator:

    def validate(
        self,
        arguments: dict,
        schema: type[BaseModel],
    ):

        try:

            validated = schema.model_validate(
                arguments
            )

            return validated.model_dump()

        except ValidationError as exc:

            raise ValueError(
                "Invalid tool arguments"
            ) from exc