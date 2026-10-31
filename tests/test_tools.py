import pytest
from pydantic import BaseModel, ValidationError

from aegis.security.policy import ToolPolicy
from aegis.tools.definition import ToolDefinition
from aegis.tools.registry import create_default_registry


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
    assert ToolPolicy().can_execute(make_tool("low"))


def test_high_risk_tool_is_rejected_without_approval():
    assert not ToolPolicy().can_execute(make_tool("high"))


def test_high_risk_tool_is_allowed_with_approval():
    assert ToolPolicy().can_execute(make_tool("high"), approval_granted=True)


def test_registry_rejects_unknown_arguments():
    with pytest.raises(ValidationError):
        create_default_registry().execute(
            "get_metrics",
            {"service_name": "payment-service", "delete_all": True},
        )


def test_registry_rejects_unknown_tool():
    with pytest.raises(ValueError):
        create_default_registry().execute("rollback_deployment", {})
