"""LLM-as-judge for semantic diagnosis correctness, routed through the model router."""

from typing import Protocol

from pydantic import BaseModel, ConfigDict, Field

from aegis.llm.errors import InvalidModelOutputError
from aegis.llm.router import ModelRouter
from aegis.llm.schemas import TaskType
from aegis.prompts.registry import PromptDefinition, render_prompt


class DiagnosisJudgeResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    correct: bool
    score: float = Field(ge=0, le=1)
    evidence_supported: bool
    explanation: str


class DiagnosisJudge(Protocol):
    async def evaluate(
        self,
        incident_input: str,
        expected_diagnosis: str,
        actual_diagnosis: str,
    ) -> DiagnosisJudgeResult: ...


class LLMDiagnosisJudge:

    def __init__(self, router: ModelRouter, prompt: PromptDefinition):
        self.router = router
        self.prompt = prompt

    async def evaluate(
        self,
        incident_input: str,
        expected_diagnosis: str,
        actual_diagnosis: str,
    ) -> DiagnosisJudgeResult:
        rendered = render_prompt(
            self.prompt,
            {
                "incident_input": incident_input,
                "expected_diagnosis": expected_diagnosis,
                "actual_diagnosis": actual_diagnosis,
            },
        )

        response = await self.router.generate(
            TaskType.EVALUATION,
            [("human", rendered)],
            response_schema=DiagnosisJudgeResult,
        )

        if not isinstance(response.content, DiagnosisJudgeResult):
            raise InvalidModelOutputError("Judge returned no structured result")

        return response.content
