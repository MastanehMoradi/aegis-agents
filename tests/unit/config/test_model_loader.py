from aegis.config.model_loader import (
    load_models_config,
)


def test_load_models_config():

    config = load_models_config(
        "config/models.yaml"
    )

    assert "diagnosis" in (
        config.models
    )

    diagnosis = (
        config.models["diagnosis"]
    )

    assert diagnosis.provider

    assert diagnosis.model_name

    assert diagnosis.temperature == 0.0

    assert diagnosis.prompt_id == "diagnosis"