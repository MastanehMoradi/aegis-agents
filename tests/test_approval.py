import pytest

from src.aegis.security.approval import ApprovalRequest
from src.aegis.security.approval_service import ApprovalService


def make_request() -> ApprovalRequest:
    return ApprovalRequest(
        trace_id="trace-test",
        action="rollback_deployment",
        arguments={"service_name": "payment-service"},
        reason="Test rollback",
    )


def test_request_starts_pending():
    service = ApprovalService()

    request = service.create(make_request())

    assert request.status == "pending"


def test_approved_request_records_decision():
    service = ApprovalService()
    request = service.create(make_request())

    result = service.decide(
        request.approval_id,
        approved=True,
        actor="operator-1",
    )

    assert result.status == "approved"
    assert result.decided_by == "operator-1"
    assert result.decided_at is not None


def test_rejected_request_cannot_be_approved_again():
    service = ApprovalService()
    request = service.create(make_request())

    service.decide(
        request.approval_id,
        approved=False,
        actor="operator-1",
    )

    with pytest.raises(ValueError):
        service.decide(
            request.approval_id,
            approved=True,
            actor="operator-2",
        )