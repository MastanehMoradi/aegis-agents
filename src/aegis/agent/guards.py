import json
from typing import Any
from src.aegis.agent.planning import InvestigationPlan


def tool_call_signature(
    tool_name: str,
    arguments: dict[str, Any],
) -> str:
    return (
        tool_name
        + ":"
        + json.dumps(
            arguments,
            sort_keys=True,
            separators=(",", ":"),
        )
    )


def is_repeated_tool_call(
    tool_name: str,
    arguments: dict[str, Any],
    recent_calls: list[str],
    window: int = 5,
) -> bool:
    signature = tool_call_signature(
        tool_name,
        arguments,
    )

    return signature in recent_calls[-window:]



def is_plan_complete(
    plan: InvestigationPlan,
) -> bool:
    return (
        len(plan.steps) > 0
        and all(
            step.status == "completed"
            for step in plan.steps
        )
    )