# Rather than coupling our evaluation module directly to OpenAI, Anthropic or Gemini, we create an interface.

from typing import Protocol

from aegis.evaluation.judge_schema import (
    DiagnosisJudgeResult,
)


class DiagnosisJudge(Protocol):

    async def evaluate(
        self,
        incident_input: str,
        expected_diagnosis: str,
        actual_diagnosis: str,
    ) -> DiagnosisJudgeResult:
        ...