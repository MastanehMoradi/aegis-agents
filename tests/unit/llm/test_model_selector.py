from aegis.llm.config import TaskRequirements
from aegis.llm.model_selector import ModelSelector
from aegis.llm.schemas import ModelCapability
from aegis.llm.config import TaskType


def test_selector_excludes_models_without_capabilities(
    registry,
):

    selector = ModelSelector(registry)

    requirements = TaskRequirements(
        task=TaskType.DIAGNOSIS,

        required_capabilities=frozenset({
            ModelCapability.REASONING,
            ModelCapability.STRUCTURED_OUTPUT,
        }),
    )

    candidates = selector.select_candidates(
        requirements
    )

    selected_profiles = [
        profile for profile, config in candidates
    ]

    assert "openai_reasoning" in selected_profiles

    assert "gemini_without_structured_output" not in (
        selected_profiles
    )