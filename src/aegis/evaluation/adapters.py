
# Evaluation system
#     |
#     | invokes
#     v
# Aegis workflow
#     |
#     | returns actual state
#     v
# Evaluation adapter
#     |
#     v
# Evaluation metrics


from typing import Any

from aegis.evaluation.schemas import (
    EvaluationOutput,
)


def adapt_aegis_output(
    state: dict[str, Any],
) -> EvaluationOutput:

    # TODO:
    # Replace these extraction paths with the
    # actual structure of your Aegis state.

    diagnosis = None
    severity = None
    retrieved_documents = []
    selected_tools = []
    executed_tools = []
    approval_requested = False

    return EvaluationOutput(
        diagnosis=diagnosis,
        severity=severity,
        retrieved_documents=(
            retrieved_documents
        ),
        selected_tools=selected_tools,
        executed_tools=executed_tools,
        approval_requested=(
            approval_requested
        ),
        workflow_success=True,
    )

# This is an adapter skeleton, not a completed integration. Do not leave workflow_success=True hardcoded when connecting it to the real workflow.
# We will need to map the fields based on your actual Aegis workflow state.