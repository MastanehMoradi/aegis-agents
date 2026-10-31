from typing import Literal

from pydantic import BaseModel, Field


class InvestigationStep(BaseModel):
    step_id: str
    objective: str
    status: Literal[
        "pending",
        "in_progress",
        "completed",
        "blocked",
    ] = "pending"
    result_summary: str | None = None


class InvestigationPlan(BaseModel):
    incident_id: str
    steps: list[InvestigationStep] = Field(
        min_length=1,
        max_length=10,
    )


from src.aegis.agents.models import (
    DiagnosisReport,
    RemediationAction,
    RemediationPlan,
)


class PlanningAgent:

    def create_plan(
        self,
        diagnosis: DiagnosisReport,
    ) -> RemediationPlan:

        if diagnosis.status == "inconclusive":
            return RemediationPlan(
                incident_id=diagnosis.incident_id,
                diagnosis=diagnosis.suspected_root_cause,
                actions=[],
                requires_human_approval=True,
            )

        if "connection pool" in (
            diagnosis.suspected_root_cause.lower()
        ):
            return RemediationPlan(
                incident_id=diagnosis.incident_id,
                diagnosis=diagnosis.suspected_root_cause,
                actions=[
                    RemediationAction(
                        tool_name="get_service_health",
                        arguments={
                            "service_name": "payment-service"
                        },
                        reason="Verify service health before remediation",
                        risk="low",
                    ),
                    RemediationAction(
                        tool_name="rollback_deployment",
                        arguments={
                            "service_name": "payment-service"
                        },
                        reason=(
                            "Rollback may restore the previous "
                            "connection-pool configuration"
                        ),
                        risk="high",
                    ),
                ],
                requires_human_approval=True,
            )

        return RemediationPlan(
            incident_id=diagnosis.incident_id,
            diagnosis=diagnosis.suspected_root_cause,
            actions=[],
        )