from src.aegis.security.policy import ToolPolicy
from src.aegis.tools.definition import ToolDefinition
from pydantic import BaseModel

class EmptyArguments(BaseModel):
    pass


def make_tool(risk: str) -> ToolDefinition:
    return ToolDefinition(
        name="test_tool",
        description="Test tool",
        function=lambda: {"ok": True},
        argument_model=EmptyArguments,
        risk=risk,
    )

def test_low_risk_tool_is_allowed():
    policy = ToolPolicy()

    assert policy.can_execute(make_tool("low"))


def test_high_risk_tool_is_rejected():
    policy = ToolPolicy()

    assert not policy.can_execute(make_tool("high"))