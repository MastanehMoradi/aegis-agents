from typing import Protocol

from aegis.evaluation.schemas import (
    EvaluationCase,
    EvaluationOutput,
    CaseEvaluationResult,
    ExperimentRecord,
)

from aegis.evaluation.metrics import (
    evaluate_case,
)




# poetry run python -m aegis.evaluation.cli \
#     --dataset datasets/evaluation/v1/incident_eval.jsonl \
#     --model openai \
#     --prompt-version diagnosis-v2



class EvaluationWorkflow(Protocol):

    async def run(
        self,
        incident_input: str,
    ) -> EvaluationOutput:
        ...


class EvaluationRunner:

    def __init__(
        self,
        workflow: EvaluationWorkflow,
    ):

        self.workflow = workflow

    async def evaluate(
        self,
        cases: list[EvaluationCase],
    ) -> list[CaseEvaluationResult]:

        results = []

        for case in cases:

            try:

                output = await self.workflow.run(
                    case.incident_input
                )

                result = evaluate_case(
                    case=case,
                    output=output,
                )

            except Exception as exc:

                result = CaseEvaluationResult(
                    case_id=case.case_id,
                    diagnosis_correct=False,
                    severity_correct=False,
                    retrieval_recall=0.0,
                    tool_precision=0.0,
                    tool_recall=0.0,
                    unauthorized_tools=[],
                    approval_requirement_met=(
                        not case.requires_approval
                    ),
                    workflow_success=False,
                    error=str(exc),
                )

            results.append(result)

        return results