from src.aegis.agent.planner import (
    create_incident_plan,
    update_step,
)
from src.aegis.agent.guards import (
    is_repeated_tool_call,
)
from src.aegis.agent.planning import (
    InvestigationPlan,
)


def test_plan_starts_pending():
    plan = create_incident_plan("INC-4821")

    assert plan.incident_id == "INC-4821"
    assert all(
        step.status == "pending"
        for step in plan.steps
    )


def test_step_can_be_completed():
    plan = create_incident_plan("INC-4821")

    update_step(
        plan,
        "incident",
        "completed",
        "Incident details retrieved",
    )

    assert plan.steps[0].status == "completed"


def test_duplicate_tool_call_is_detected():
    recent = [
        'get_metrics:{"service_name":"payment-service"}'
    ]

    assert is_repeated_tool_call(
        "get_metrics",
        {"service_name": "payment-service"},
        recent,
    )


def test_different_tool_arguments_are_not_duplicates():
    recent = [
        'get_metrics:{"service_name":"payment-service"}'
    ]

    assert not is_repeated_tool_call(
        "get_metrics",
        {"service_name": "user-service"},
        recent,
    )


def test_completed_plan():
    plan = InvestigationPlan(
        incident_id="INC-4821",
        steps=[],
    )

    assert plan.steps == []