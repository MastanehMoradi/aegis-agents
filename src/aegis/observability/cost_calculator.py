from dataclasses import dataclass


@dataclass(frozen=True)
class ModelPricing:
    input_price_per_million: float
    output_price_per_million: float


class CostCalculator:

    def __init__(
        self,
        pricing: dict[str, ModelPricing],
    ):
        self.pricing = pricing

    def calculate(
        self,
        model_name: str,
        input_tokens: int,
        output_tokens: int,
    ) -> float:

        if input_tokens < 0 or output_tokens < 0:
            raise ValueError("Token counts cannot be negative")

        model_pricing = self.pricing.get(model_name)

        if model_pricing is None:
            raise ValueError(
                f"Pricing not configured for model: {model_name}"
            )

        input_cost = (
            input_tokens
            / 1_000_000
            * model_pricing.input_price_per_million
        )

        output_cost = (
            output_tokens
            / 1_000_000
            * model_pricing.output_price_per_million
        )

        return input_cost + output_cost