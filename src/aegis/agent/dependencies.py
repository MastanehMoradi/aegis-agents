from src.aegis.security.approval_service import ApprovalService
from src.aegis.security.execution_service import ExecutionService
from src.aegis.tools.registry import create_default_registry


approval_service = ApprovalService(ttl_minutes=15)

tool_registry = create_default_registry()

execution_service = ExecutionService(
    registry=tool_registry,
    approvals=approval_service,
)