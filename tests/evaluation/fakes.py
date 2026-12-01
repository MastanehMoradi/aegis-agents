from aegis.evaluation.schemas import (
    EvaluationOutput,
)


class FakeEvaluationWorkflow:

    async def run(
        self,
        incident_input: str,
    ) -> EvaluationOutput:

        if "northern district" in (
            incident_input.lower()
        ):

            return EvaluationOutput(
                diagnosis=(
                    "network_connectivity_failure"
                ),

                severity="high",

                retrieved_documents=[
                    "network_connectivity_runbook"
                ],

                selected_tools=[
                    "get_service_metrics"
                ],

                executed_tools=[
                    "get_service_metrics"
                ],

                approval_requested=False,

                workflow_success=True,

                latency_ms=100,

                input_tokens=100,

                output_tokens=50,
            )

        return EvaluationOutput(
            diagnosis="unknown",
            severity="medium",
            workflow_success=True,
        )