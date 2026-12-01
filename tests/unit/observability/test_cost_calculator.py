import pytest

from aegis.observability.cost_calculator import (
    CostCalculator,
    ModelPricing,
)


@pytest.fixture
def calculator():
    return CostCalculator(
        pricing={
            "example-model-a": ModelPricing(
                input_price_per_million=2.0,
                output_price_per_million=8.0,
            )
        }
    )


def test_calculates_cost(calculator):

    cost = calculator.calculate(
        model_name="example-model-a",
        input_tokens=10_000,
        output_tokens=2_000,
    )

    assert cost == pytest.approx(0.036)


def test_unknown_model_raises_error(calculator):

    with pytest.raises(ValueError):
        calculator.calculate(
            model_name="unknown-model",
            input_tokens=100,
            output_tokens=100,
        )


def test_negative_token_count_is_rejected(calculator):

    with pytest.raises(ValueError):
        calculator.calculate(
            model_name="example-model-a",
            input_tokens=-1,
            output_tokens=100,
        )