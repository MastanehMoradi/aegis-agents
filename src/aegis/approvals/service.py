class ApprovalService:

    def create_request(
        self,
        incident_id: str,
        tenant_id: str,
        action: str,
        action_parameters: dict,
        requested_by: str,
    ) -> ApprovalRequest:
        ...

    def approve(
        self,
        approval_id: str,
        reviewer_id: str,
        tenant_id: str,
    ) -> ApprovalRequest:
        ...

    def reject(
        self,
        approval_id: str,
        reviewer_id: str,
        tenant_id: str,
    ) -> ApprovalRequest:
        ...

    def get_request(
        self,
        approval_id: str,
        tenant_id: str,
    ) -> ApprovalRequest:
        ...