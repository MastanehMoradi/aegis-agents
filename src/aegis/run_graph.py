from uuid import uuid4

from src.aegis.agents.investigation import InvestigationAgent
from src.aegis.agents.diagnosis import DiagnosisAgent
from src.aegis.agents.planning import PlanningAgent

from src.aegis.graph.workflow import AegisGraph


# Use your existing initialized tool registry.
tool_registry = ...

# Use your existing execution service.
execution_service = ...


def execute_plan(plan: dict) -> dict:
    results = []

    for action in plan["actions"]:
        outcome = execution_service.execute(
            tool_name=action["tool_name"],
            arguments=action["arguments"],
            trace_id=trace_id,
            reason=action["reason"],
            evidence=[],
        )

        results.append({
            "tool_name": action["tool_name"],
            "status": outcome.status,
            "approval_id": outcome.approval_id,
            "result": outcome.result,
            "message": outcome.message,
        })

        # Stop when approval is needed or execution is not complete.
        if outcome.status != "completed":
            return {
                "status": outcome.status,
                "results": results,
            }

    return {
        "status": "completed",
        "results": results,
    }


trace_id = str(uuid4())

graph_factory = AegisGraph(
    investigation_agent=InvestigationAgent(tool_registry),
    diagnosis_agent=DiagnosisAgent(),
    planning_agent=PlanningAgent(),
    execute_plan=execute_plan,
)

graph = graph_factory.build()

config = {
    "configurable": {
        "thread_id": "aegis-INC-4821",
    }
}

result = graph.invoke(
    {
        "incident_id": "INC-4821",
        "trace_id": trace_id,
    },
    config=config,
)

print(result)