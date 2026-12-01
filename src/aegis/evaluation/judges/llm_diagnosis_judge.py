from aegis.evaluation.judge_schema import (
    DiagnosisJudgeResult,
)

from aegis.evaluation.prompts import (
    DIAGNOSIS_JUDGE_PROMPT,
)


# Since Aegis already has a multi-provider LLM architecture, we should reuse its reliable LLM client rather than create a separate, unmanaged LLM integration.
# The following is an adapter template. The exact invocation will depend on the structured-output API of your existing router/client.

class LLMDiagnosisJudge:

    def __init__(
        self,
        structured_llm,
    ):

        self.structured_llm = structured_llm

    async def evaluate(
        self,
        incident_input: str,
        expected_diagnosis: str,
        actual_diagnosis: str,
    ) -> DiagnosisJudgeResult:

        prompt = (
            DIAGNOSIS_JUDGE_PROMPT
            .replace(
                "{incident_input}",
                incident_input,
            )
            .replace(
                "{expected_diagnosis}",
                expected_diagnosis,
            )
            .replace(
                "{actual_diagnosis}",
                actual_diagnosis,
            )
        )

        result = await (
            self.structured_llm.ainvoke(
                prompt
            )
        )

        return (
            DiagnosisJudgeResult
            .model_validate(result)
        )