
from aegis.mcp.tool_adapter import MCPToolDefinition


class SecureToolExecutor:

    def __init__(
        self,
        registry,
        tenant_tool_policy,
        security_policy,
        approval_service,
        execution_service,
    ):

        self.registry = registry
        self.security_policy = security_policy
        self.tenant_tool_policy = tenant_tool_policy
        self.approval_service = approval_service
        self.execution_service = execution_service

    async def execute(
        self,
        tool_name: str,
        arguments: dict,
        authenticated_role: str,
        tenant,
    ):

        self.tenant_tool_policy.authorize(
            tenant=tenant,
            tool_name=tool_name,
        )
        self.tenant_tool_policy.authorize(tenant, tool_name)

        
        decision = self.security_policy.evaluate(
            tool_name=tool_name,
            user_role=authenticated_role,
        )

        if not decision.allowed:
            raise PermissionError(decision.reason)


         # Always validate authorization and approval first.
        await self.approval_service.authorize(
            tool_name,
            arguments,
        )

        definition = self.tool_registry.get(tool_name)

        if isinstance(definition, MCPToolDefinition):

            return await self.mcp_executor.execute(
                tool_name,
                arguments,
            )

        # return await self.internal_executor.execute(
        #     tool_name,
        #     arguments,
        # )
       

        tool = self.registry.get(tool_name)

        # Validate arguments using the tool's own Pydantic model.
        validated_arguments = (
            tool.argument_model.model_validate(arguments)
        )

        if decision.requires_approval:

            approval = self.approval_service.request_approval(
                tool_name=tool_name,
                arguments=validated_arguments.model_dump(),
            )

            if not approval.approved:
                raise PermissionError(
                    "Human approval not granted."
                )

        return self.execution_service.execute(
            tool=tool,
            arguments=validated_arguments,
        )








class SecureToolExecutor:

    def __init__(
        self,
        tool_registry,
        security_policy,
        input_validator,
        approval_service,
        internal_executor,
        mcp_executor,
        audit_logger,
    ):

        self.tool_registry = tool_registry
        self.security_policy = security_policy
        self.input_validator = input_validator
        self.approval_service = approval_service
        self.internal_executor = internal_executor
        self.mcp_executor = mcp_executor
        self.audit_logger = audit_logger

    async def execute(
        self,
        tool_name: str,
        arguments: dict,
        *,
        user_role: str,
        execution_context: dict,
    ):

        # 1. Security policy
        config = self.security_policy.check_permission(
            tool_name,
            user_role=user_role,
        )

        # 2. Retrieve trusted tool definition
        definition = self.tool_registry.get(
            tool_name
        )

        # 3. Validate arguments against trusted schema
        validated_arguments = (
            self.input_validator.validate(
                arguments,
                definition.input_model,
            )
        )

        # 4. Approval
        if config.requires_approval:

            approved = await self.approval_service.request_approval(
                tool_name=tool_name,
                arguments=validated_arguments,
                execution_context=execution_context,
            )

            if not approved:

                await self.audit_logger.log(
                    event="tool_rejected",
                    tool_name=tool_name,
                )

                raise PermissionError(
                    "Tool execution rejected"
                )

        # 5. Execute
        if definition.execution_type == "mcp":

            result = await self.mcp_executor.execute(
                tool_name,
                validated_arguments,
            )

        else:

            result = await self.internal_executor.execute(
                tool_name,
                validated_arguments,
            )

        # 6. Audit
        await self.audit_logger.log(
            event="tool_executed",
            tool_name=tool_name,
            execution_context=execution_context,
        )

        return result