from aegis.evaluation.judge import DiagnosisJudge
from aegis.evaluation.metrics import evaluate_case
from aegis.evaluation.schemas import CaseEvaluationResult, EvaluationCase
from aegis.evaluation.target import EvaluationTarget


class EvaluationRunner:

    def __init__(self, target: EvaluationTarget, judge: DiagnosisJudge | None = None):
        self.target = target
        self.judge = judge

    async def evaluate(self, cases: list[EvaluationCase]) -> list[CaseEvaluationResult]:
        return [await self._evaluate_case(case) for case in cases]

    async def _evaluate_case(self, case: EvaluationCase) -> CaseEvaluationResult:
        try:
            output = await self.target.run(case)
        except Exception as exc:
            return CaseEvaluationResult(
                case_id=case.case_id,
                diagnosis_correct=False,
                severity_correct=False,
                retrieval_recall=0.0,
                tool_precision=0.0,
                tool_recall=0.0,
                approval_requirement_met=not case.requires_approval,
                workflow_success=False,
                error=f"{type(exc).__name__}: {exc}",
            )

        result = evaluate_case(case, output)

        if self.judge is not None and output.diagnosis_text:
            verdict = await self.judge.evaluate(
                case.incident_input,
                case.expected_diagnosis,
                output.diagnosis_text,
            )
            result = result.model_copy(
                update={
                    "judge_diagnosis_correct": verdict.correct,
                    "judge_diagnosis_score": verdict.score,
                    "judge_evidence_supported": verdict.evidence_supported,
                    "judge_explanation": verdict.explanation,
                }
            )

        return result
