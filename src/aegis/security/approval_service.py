from datetime import datetime, timedelta, timezone

from src.aegis.security.approval import ApprovalRequest
from threading import RLock


class ApprovalService:
    def __init__(self, ttl_minutes: int = 15) -> None:
        if ttl_minutes <= 0:
            raise ValueError("ttl_minutes must be positive")

        self._ttl = timedelta(minutes=ttl_minutes)
        self._requests: dict[str, ApprovalRequest] = {}
        self._lock = RLock()

    def create(
        self,
        request: ApprovalRequest,
    ) -> ApprovalRequest:
        self._requests[request.approval_id] = request
        return request

    def get(self, approval_id: str) -> ApprovalRequest:
        request = self._requests.get(approval_id)

        if request is None:
            raise ValueError("Approval request not found")

        return request

    def decide(
        self,
        approval_id: str,
        *,
        approved: bool,
        actor: str,
    ) -> ApprovalRequest:
        request = self.get(approval_id)

        if request.status != "pending":
            raise ValueError("Request is no longer pending")

        now = datetime.now(timezone.utc)

        if now - request.requested_at > self._ttl:
            request.status = "expired"
            raise ValueError("Approval request has expired")

        request.status = "approved" if approved else "rejected"
        request.decided_by = actor
        request.decided_at = now

        return request


def claim_for_execution(
    self,
    approval_id: str,
    *,
    expected_action: str,
    expected_arguments: dict,
) -> ApprovalRequest:
    with self._lock:
        request = self.get(approval_id)

        if request.status != "approved":
            raise PermissionError(
                "Approval is not available for execution."
            )

        now = datetime.now(timezone.utc)

        if now - request.requested_at > self._ttl:
            request.status = "expired"
            raise PermissionError("Approval has expired.")

        if request.action != expected_action:
            raise PermissionError("Approved action does not match.")

        if request.arguments != expected_arguments:
            raise PermissionError("Approved arguments do not match.")

        # Claim the approval before starting the side effect.
        request.status = "executing"
        return request


def finish_execution(
    self,
    approval_id: str,
    *,
    succeeded: bool,
) -> ApprovalRequest:
    with self._lock:
        request = self.get(approval_id)

        if request.status != "executing":
            raise ValueError("Approval is not being executed.")

        request.status = "executed" if succeeded else "failed"
        return request