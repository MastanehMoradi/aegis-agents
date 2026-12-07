"""Human approval of high-risk actions, with tenant isolation and separation of duties."""

import threading
import uuid
from collections.abc import Callable
from datetime import datetime, timedelta, timezone
from typing import Any

from aegis.approvals.models import ApprovalAction, ApprovalRequest


class ApprovalError(Exception):
    pass


class ApprovalNotFoundError(ApprovalError):
    pass


class ApprovalService:
    """In-memory store; replace with a database for multi-replica deployments."""

    def __init__(
        self,
        approver_roles: frozenset[str],
        *,
        ttl: timedelta = timedelta(hours=4),
        clock: Callable[[], datetime] = lambda: datetime.now(timezone.utc),
    ):
        self.approver_roles = approver_roles
        self._ttl = ttl
        self._clock = clock
        self._requests: dict[str, ApprovalRequest] = {}
        self._lock = threading.Lock()

    def create(
        self,
        *,
        tenant_id: str,
        incident_id: str,
        thread_id: str,
        actions: list[ApprovalAction],
        requested_by: str,
    ) -> ApprovalRequest:
        if not actions:
            raise ValueError("An approval request needs at least one action")

        now = self._clock()
        request = ApprovalRequest(
            approval_id=f"APR-{uuid.uuid4().hex[:12]}",
            tenant_id=tenant_id,
            incident_id=incident_id,
            thread_id=thread_id,
            actions=actions,
            requested_by=requested_by,
            requested_at=now,
            expires_at=now + self._ttl,
        )

        with self._lock:
            self._requests[request.approval_id] = request

        return request

    def get(self, approval_id: str, tenant_id: str) -> ApprovalRequest:
        with self._lock:
            request = self._requests.get(approval_id)

            # Another tenant's request is reported as missing, not forbidden.
            if request is None or request.tenant_id != tenant_id:
                raise ApprovalNotFoundError(f"Approval not found: {approval_id}")

            return self._expire_if_needed(request)

    def decide(
        self,
        *,
        approval_id: str,
        tenant_id: str,
        reviewer_id: str,
        reviewer_roles: frozenset[str],
        approved: bool,
        comment: str | None = None,
    ) -> ApprovalRequest:
        if not self.approver_roles & reviewer_roles:
            raise PermissionError("Reviewer is not allowed to approve actions")

        with self._lock:
            request = self._requests.get(approval_id)
            if request is None or request.tenant_id != tenant_id:
                raise ApprovalNotFoundError(f"Approval not found: {approval_id}")

            request = self._expire_if_needed(request)

            if request.status != "PENDING":
                raise ApprovalError(f"Approval is already {request.status}")

            if reviewer_id == request.requested_by:
                raise PermissionError("Requesters cannot approve their own actions")

            decided = request.model_copy(
                update={
                    "status": "APPROVED" if approved else "REJECTED",
                    "reviewer_id": reviewer_id,
                    "comment": comment,
                    "decided_at": self._clock(),
                }
            )
            self._requests[approval_id] = decided
            return decided

    def verify_action(
        self,
        *,
        approval_id: str,
        tenant_id: str,
        tool_name: str,
        arguments: dict[str, Any],
    ) -> ApprovalRequest:
        """Raise unless this exact action was approved for this tenant."""
        request = self.get(approval_id, tenant_id)

        if request.status != "APPROVED":
            raise PermissionError(f"Approval {approval_id} is {request.status}")

        if not any(
            action.tool_name == tool_name and action.arguments == arguments
            for action in request.actions
        ):
            raise PermissionError(
                f"Action '{tool_name}' is not covered by approval {approval_id}"
            )

        return request

    def _expire_if_needed(self, request: ApprovalRequest) -> ApprovalRequest:
        if request.status == "PENDING" and self._clock() >= request.expires_at:
            request = request.model_copy(update={"status": "EXPIRED"})
            self._requests[request.approval_id] = request
        return request
