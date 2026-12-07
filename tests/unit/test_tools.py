import pytest

from aegis.approvals.models import ApprovalAction
from aegis.mcp_servers.monitoring import mcp as monitoring_server
from aegis.security.context import ExecutionContext
from aegis.tools.definition import ToolValidationError
from aegis.tools.executor import ToolDeniedError, ToolExecutionError
from aegis.tools.mcp import MCPToolProvider


@pytest.fixture
def executor(container):
    return container.tool_executor


async def test_unknown_tool_is_denied(executor, operator):
    with pytest.raises(ToolDeniedError, match="no security rule"):
        await executor.execute("drop_database", {}, operator)


async def test_disabled_tool_is_denied_even_for_operators(executor, operator):
    with pytest.raises(ToolDeniedError, match="disabled"):
        await executor.execute("delete_incident", {"incident_id": "INC-4821"}, operator)


async def test_role_is_enforced(executor, operator):
    viewer = operator.model_copy(update={"roles": frozenset({"incident_viewer"})})

    assert (await executor.execute("get_metrics", {"service_name": "payment-service"}, viewer)).output
    with pytest.raises(ToolDeniedError, match="requires one of roles"):
        await executor.execute("rollback_deployment", {"service_name": "payment-service"}, viewer)


async def test_arguments_are_validated_against_schema(executor, operator):
    with pytest.raises(ToolValidationError):
        await executor.execute(
            "get_metrics", {"service_name": "payment-service", "delete_all": True}, operator
        )


async def test_high_risk_tool_requires_matching_approval(container, executor, operator, decide):
    arguments = {"service_name": "payment-service"}

    with pytest.raises(ToolDeniedError, match="approval required"):
        await executor.execute("rollback_deployment", arguments, operator)

    request = container.approvals.create(
        tenant_id=operator.tenant_id,
        incident_id="INC-4821",
        thread_id="thread-1",
        requested_by=operator.user_id,
        actions=[ApprovalAction(tool_name="rollback_deployment", arguments=arguments, risk="high")],
    )
    approved = operator.model_copy(update={"approval_id": request.approval_id})

    with pytest.raises(ToolDeniedError, match="PENDING"):
        await executor.execute("rollback_deployment", arguments, approved)

    decide(request.approval_id)

    with pytest.raises(ToolDeniedError, match="not covered"):
        await executor.execute("restart_service", arguments, approved)

    first = await executor.execute("rollback_deployment", arguments, approved)
    second = await executor.execute("rollback_deployment", arguments, approved)
    assert first.output["status"] == "succeeded"
    assert second.from_cache is True


async def test_requester_cannot_approve_own_action(container, operator):
    request = container.approvals.create(
        tenant_id=operator.tenant_id,
        incident_id="INC-4821",
        thread_id="thread-1",
        requested_by="bob",
        actions=[ApprovalAction(tool_name="restart_service", arguments={}, risk="high")],
    )

    with pytest.raises(PermissionError, match="own actions"):
        container.approvals.decide(
            approval_id=request.approval_id,
            tenant_id=operator.tenant_id,
            reviewer_id="bob",
            reviewer_roles=frozenset({"incident_approver"}),
            approved=True,
        )


async def test_tool_output_secrets_are_redacted(container, executor, operator):
    from aegis.tools.definition import ToolDefinition

    container.tools.register(
        ToolDefinition(name="get_metrics_raw", description="", handler=lambda: "api_key=sk-123 ok")
    )
    container.tool_executor.policy.config.tools["get_metrics_raw"] = (
        container.tool_executor.policy.config.tools["get_metrics"]
    )

    result = await executor.execute("get_metrics_raw", {}, operator)

    assert result.output == "api_key=[REDACTED] ok"
    assert "secrets_redacted" in result.flags


async def test_bad_input_from_one_tenant_does_not_trip_breaker_for_others(executor, operator):
    attacker = operator.model_copy(update={"tenant_id": "evil"})
    for _ in range(5):
        with pytest.raises(ToolExecutionError):
            await executor.execute("get_metrics", {"service_name": "no-such-svc"}, attacker)

    result = await executor.execute("get_metrics", {"service_name": "payment-service"}, operator)

    assert result.output["error_rate"] == 0.37


async def test_mcp_tools_are_discovered_and_executed_securely(container, executor, operator):
    provider = MCPToolProvider(container.tools)
    try:
        registered = await provider.connect("monitoring", monitoring_server)
        assert registered == ["monitoring__get_recent_deployments"]

        result = await executor.execute(
            "monitoring__get_recent_deployments", {"service_name": "payment-service"}, operator
        )
        assert result.output["deployments"][0]["version"] == "2.14.0"

        with pytest.raises(ToolValidationError):
            await executor.execute("monitoring__get_recent_deployments", {}, operator)

        outsider = ExecutionContext(tenant_id="t", user_id="u", roles=frozenset({"guest"}))
        with pytest.raises(ToolDeniedError):
            await executor.execute(
                "monitoring__get_recent_deployments", {"service_name": "payment-service"}, outsider
            )
    finally:
        await provider.aclose()


async def test_investigation_uses_mcp_evidence_when_available(container, operator):
    provider = MCPToolProvider(container.tools)
    try:
        await provider.connect("monitoring", monitoring_server)
        result = await container.workflow.start("INC-4821", operator)
    finally:
        await provider.aclose()

    sources = {item["source"] for item in result.state["investigation"]["evidence"]}
    assert "monitoring__get_recent_deployments" in sources
