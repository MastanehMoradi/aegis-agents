from aegis.config import load_mcp_servers_config, load_models_config, load_tool_security_config
from aegis.llm.schemas import TaskType
from aegis.prompts.registry import PromptRegistry
from aegis.settings import PROJECT_ROOT

CONFIG = PROJECT_ROOT / "config"


def test_every_task_has_a_policy_and_an_existing_prompt():
    models = load_models_config(CONFIG / "models.yaml")
    prompts = PromptRegistry(PROJECT_ROOT / "prompts")

    assert set(models.tasks) == set(TaskType)
    for policy in models.tasks.values():
        prompts.load(policy.prompt_id, policy.prompt_version)

    providers = {profile.provider for profile in models.profiles.values()}
    assert providers == {"openai", "anthropic", "gemini"}


def test_every_registered_tool_has_a_security_rule(container):
    rules = load_tool_security_config(CONFIG / "tool_security.yaml").tools

    assert {tool.name for tool in container.tools.list()} <= set(rules)


def test_mcp_servers_config_is_valid():
    servers = load_mcp_servers_config(CONFIG / "mcp_servers.yaml").servers

    assert servers["monitoring"].target() == "http://localhost:8001/mcp"
