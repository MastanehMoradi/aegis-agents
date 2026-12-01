# registry tests.
from pathlib import Path

from aegis.prompts.registry import (
    PromptRegistry,
)


def test_load_diagnosis_prompt():

    registry = PromptRegistry(
        root_dir="prompts"
    )

    prompt = registry.load(
        "diagnosis",
        "v1",
    )

    assert prompt.prompt_id == "diagnosis"

    assert prompt.version == "v1"

    assert (
        "incident_input"
        in prompt.variables
    )

    assert prompt.content_hash


def test_prompt_hash_is_stable():

    registry = PromptRegistry(
        root_dir="prompts"
    )

    first = registry.load(
        "diagnosis",
        "v1",
    )

    second = registry.load(
        "diagnosis",
        "v1",
    )

    assert (
        first.content_hash
        == second.content_hash
    )


def test_prompt_versions_have_different_hashes():

    registry = PromptRegistry(
        root_dir="prompts"
    )

    v1 = registry.load(
        "diagnosis",
        "v1",
    )

    v2 = registry.load(
        "diagnosis",
        "v2",
    )

    assert (
        v1.content_hash
        != v2.content_hash
    )


def test_missing_prompt():

    registry = PromptRegistry(
        root_dir="prompts"
    )

    try:

        registry.load(
            "diagnosis",
            "v999",
        )

        assert False

    except FileNotFoundError:

        assert True