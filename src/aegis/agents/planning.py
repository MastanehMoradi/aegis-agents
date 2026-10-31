from aegis.agents.models import (
    DiagnosisReport,
    InvestigationReport,
    RemediationAction,
    RemediationPlan,
)


class PlanningAgent:
    """Proposes remediation actions. It never executes them."""

    def create_plan(
        self,
        diagnosis: DiagnosisReport,
        investigation: InvestigationReport,
    ) -> RemediationPlan:
        service_name = investigation.service_name

        if (
            diagnosis.status != "inconclusive"
            and "connection pool" in diagnosis.suspected_root_cause.lower()
        ):
            return RemediationPlan(
                incident_id=diagnosis.incident_id,
                diagnosis=diagnosis.suspected_root_cause,
                actions=[
                    RemediationAction(
                        tool_name="get_service_health",
                        arguments={"service_name": service_name},
                        reason="Verify service health before remediation",
                        risk="low",
                    ),
                    RemediationAction(
                        tool_name="rollback_deployment",
                        arguments={"service_name": service_name},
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
            requires_human_approval=False,
        )
