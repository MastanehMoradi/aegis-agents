from src.aegis.agent.planning import (
    InvestigationPlan,
    InvestigationStep,
)


def create_incident_plan(
    incident_id: str,
) -> InvestigationPlan:
    return InvestigationPlan(
        incident_id=incident_id,
        steps=[
            InvestigationStep(
                step_id="incident",
                objective="Retrieve incident details",
            ),
            InvestigationStep(
                step_id="monitoring",
                objective=(
                    "Inspect health, logs, and metrics"
                ),
            ),
            InvestigationStep(
                step_id="runbooks",
                objective="Search relevant runbooks",
            ),
            InvestigationStep(
                step_id="history",
                objective="Search historical incidents",
            ),
            InvestigationStep(
                step_id="assessment",
                objective=(
                    "Assess evidence and report findings"
                ),
            ),
        ],
    )


def update_step(
    plan: InvestigationPlan,
    step_id: str,
    status: Literal[
        "pending",
        "in_progress",
        "completed",
        "blocked",
    ],
    result_summary: str | None = None,
) -> None:
    for step in plan.steps:
        if step.step_id == step_id:
            step.status = status
            step.result_summary = result_summary
            return

    raise ValueError(f"Unknown step: {step_id}")