"""Secure tool executor: every tool call made by Aegis goes through here."""

import asyncio
import inspect
import json
import time
from dataclasses import dataclass, field
from typing import Any

from aegis.approvals.service import ApprovalError, ApprovalService
from aegis.observability.telemetry import Telemetry, ToolCallRecord
from aegis.reliability.resilience import ReliabilityPolicy, ResilientExecutor
from aegis.security.audit import SecurityAuditLogger
from aegis.security.content import sanitize_untrusted
from aegis.security.context import ExecutionContext
from aegis.security.policy import ToolSecurityPolicy
from aegis.tools.definition import ToolDefinition
from aegis.tools.registry import ToolRegistry, UnknownToolError


class ToolDeniedError(PermissionError):
    pass


class ToolExecutionError(RuntimeError):
    pass


@dataclass
class ToolResult:
    tool_name: str
    output: Any
    # Tool output is untrusted data; flags describe sanitisation applied to it.
    flags: list[str] = field(default_factory=list)
    from_cache: bool = False


class SecureToolExecutor:
    """policy -> argument validation -> approval -> resilient execution -> sanitisation -> audit."""

    def __init__(
        self,
        registry: ToolRegistry,
        policy: ToolSecurityPolicy,
        approvals: ApprovalService,
        *,
        telemetry: Telemetry,
        audit: SecurityAuditLogger | None = None,
        reliability: ReliabilityPolicy | None = None,
    ):
        self.registry = registry
        self.policy = policy
        self.approvals = approvals
        self.telemetry = telemetry
        self.audit = audit or SecurityAuditLogger()
        self._reliability = reliability or ReliabilityPolicy(max_attempts=2)
        self._executors: dict[str, ResilientExecutor] = {}
        self._completed_actions: dict[str, ToolResult] = {}

    async def execute(
        self,
        tool_name: str,
        arguments: dict[str, Any],
        context: ExecutionContext,
    ) -> ToolResult:
        started = time.perf_counter()

        with self.telemetry.span(
            "tool.execute",
            tool=tool_name,
            tenant_id=context.tenant_id,
            incident_id=context.incident_id,
            trace_id=context.trace_id,
        ):
            decision = self.policy.evaluate(tool_name, context.roles)
            if not decision.allowed:
                self._deny(tool_name, "unknown", decision.reason, context, started)

            try:
                tool = self.registry.get(tool_name)
            except UnknownToolError as exc:
                self._deny(tool_name, "unknown", str(exc), context, started)

            validated = tool.validate(arguments)

            idempotency_key = None
            if decision.requires_approval:
                idempotency_key = self._authorize_approved_action(
                    tool, validated, context, started
                )
                cached = self._completed_actions.get(idempotency_key)
                if cached is not None:
                    return ToolResult(tool.name, cached.output, cached.flags, from_cache=True)

            result = await self._run(tool, validated, context, started)

            if idempotency_key is not None:
                self._completed_actions[idempotency_key] = result

            return result

    def _authorize_approved_action(
        self,
        tool: ToolDefinition,
        arguments: dict[str, Any],
        context: ExecutionContext,
        started: float,
    ) -> str:
        if not context.approval_id:
            self._deny(tool.name, tool.source, "Human approval required", context, started)

        try:
            self.approvals.verify_action(
                approval_id=context.approval_id,
                tenant_id=context.tenant_id,
                tool_name=tool.name,
                arguments=arguments,
            )
        except (ApprovalError, PermissionError) as exc:
            self._deny(tool.name, tool.source, str(exc), context, started)

        # Approved actions run at most once, even if the workflow is resumed twice.
        return ":".join(
            [
                context.tenant_id,
                context.approval_id,
                tool.name,
                json.dumps(arguments, sort_keys=True),
            ]
        )

    async def _run(
        self,
        tool: ToolDefinition,
        arguments: dict[str, Any],
        context: ExecutionContext,
        started: float,
    ) -> ToolResult:
        rule = self.policy.rule_for(tool.name)
        kwargs = {**arguments, "context": context} if tool.needs_context else arguments

        async def call() -> Any:
            if inspect.iscoroutinefunction(tool.handler):
                return await tool.handler(**kwargs)
            # Run blocking handlers in a thread so timeouts can still fire.
            return await asyncio.to_thread(tool.handler, **kwargs)

        try:
            output = await self._executor_for(tool).run(call, idempotent=tool.read_only)
        except Exception as exc:
            self._record(tool, "failure", context, started, type(exc).__name__)
            self.audit.log(
                "tool_failed",
                tool_name=tool.name,
                tenant_id=context.tenant_id,
                user_id=context.user_id,
                error_type=type(exc).__name__,
            )
            raise ToolExecutionError(f"Tool '{tool.name}' failed: {exc}") from exc

        flags: set[str] = set()
        output = _sanitize(output, rule.max_output_chars, flags)

        self._record(tool, "success", context, started)
        self.audit.log(
            "tool_executed",
            tool_name=tool.name,
            tenant_id=context.tenant_id,
            user_id=context.user_id,
            incident_id=context.incident_id,
            approval_id=context.approval_id,
        )
        return ToolResult(tool.name, output, sorted(flags))

    def _executor_for(self, tool: ToolDefinition) -> ResilientExecutor:
        executor = self._executors.get(tool.name)
        if executor is None:
            rule = self.policy.rule_for(tool.name)
            policy = self._reliability.model_copy(
                update={"timeout_seconds": rule.timeout_seconds}
            )
            executor = self._executors[tool.name] = ResilientExecutor(policy)
        return executor

    def _deny(
        self,
        tool_name: str,
        source: str,
        reason: str,
        context: ExecutionContext,
        started: float,
    ):
        self.telemetry.record_tool_call(
            ToolCallRecord(
                trace_id=context.trace_id,
                tool_name=tool_name,
                source=source,
                status="denied",
                latency_ms=(time.perf_counter() - started) * 1000,
            )
        )
        self.audit.log(
            "tool_denied",
            tool_name=tool_name,
            tenant_id=context.tenant_id,
            user_id=context.user_id,
            reason=reason,
        )
        raise ToolDeniedError(reason)

    def _record(
        self,
        tool: ToolDefinition,
        status: str,
        context: ExecutionContext,
        started: float,
        error_type: str | None = None,
    ) -> None:
        self.telemetry.record_tool_call(
            ToolCallRecord(
                trace_id=context.trace_id,
                tool_name=tool.name,
                source=tool.source,
                status=status,
                latency_ms=(time.perf_counter() - started) * 1000,
                error_type=error_type,
            )
        )


def _sanitize(value: Any, max_chars: int, flags: set[str]) -> Any:
    if isinstance(value, str):
        cleaned, found = sanitize_untrusted(value, max_chars)
        flags.update(found)
        return cleaned
    if isinstance(value, dict):
        return {key: _sanitize(item, max_chars, flags) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_sanitize(item, max_chars, flags) for item in value]
    return value
