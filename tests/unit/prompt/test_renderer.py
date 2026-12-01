import pytest

from aegis.prompts.registry import (
    PromptRegistry,
)

from aegis.prompts.renderer import (
    PromptRenderer,
)


def test_render_prompt():

    registry = PromptRegistry(
        root_dir="prompts"
    )

    prompt = registry.load(
        "diagnosis",
        "v1",
    )

    renderer = PromptRenderer()

    result = renderer.render(
        prompt,
        {
            "incident_input": (
                "Three cameras are offline."
            )
        },
    )

    assert (
        "Three cameras are offline."
        in result
    )


def test_missing_variable():

    registry = PromptRegistry(
        root_dir="prompts"
    )

    prompt = registry.load(
        "diagnosis",
        "v1",
    )

    renderer = PromptRenderer()

    with pytest.raises(ValueError):

        renderer.render(
            prompt,
            {},
        )


def test_unexpected_variable():

    registry = PromptRegistry(
        root_dir="prompts"
    )

    prompt = registry.load(
        "diagnosis",
        "v1",
    )

    renderer = PromptRenderer()

    with pytest.raises(ValueError):

        renderer.render(
            prompt,
            {
                "incident_input": "Test",
                "unknown_variable": "value",
            },
        )