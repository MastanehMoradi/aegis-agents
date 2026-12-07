import pytest

from aegis.prompts.registry import PromptRegistry, render_prompt
from aegis.settings import PROJECT_ROOT

registry = PromptRegistry(PROJECT_ROOT / "prompts")


def test_load_prompt_extracts_variables_and_hash():
    prompt = registry.load("diagnosis", "v1")

    assert prompt.variables == ["incident_input"]
    assert prompt.content_hash == registry.load("diagnosis", "v1").content_hash
    assert prompt.content_hash != registry.load("diagnosis", "v2").content_hash


def test_missing_prompt_version():
    with pytest.raises(FileNotFoundError):
        registry.load("diagnosis", "v999")


@pytest.mark.parametrize(("prompt_id", "version"), [("../secrets", "v1"), ("diagnosis", "../v1")])
def test_path_traversal_is_rejected(prompt_id, version):
    with pytest.raises(ValueError):
        registry.load(prompt_id, version)


def test_render_requires_exact_variables():
    prompt = registry.load("diagnosis", "v1")

    assert "Three cameras are offline." in render_prompt(prompt, {"incident_input": "Three cameras are offline."})
    with pytest.raises(ValueError, match="Missing"):
        render_prompt(prompt, {})
    with pytest.raises(ValueError, match="Unexpected"):
        render_prompt(prompt, {"incident_input": "x", "other": "y"})
