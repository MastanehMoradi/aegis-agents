from langchain_openai import ChatOpenAI

from aegis.evaluation.models import DiagnosisEvaluation
from aegis.reliability.circuit_breaker import CircuitBreaker
from aegis.reliability.llm_resilience import reliable_llm_call


class DiagnosisJudge:

    def __init__(self, model: str):

        self.llm = ChatOpenAI(
            model=model,
            temperature=0,
        ).with_structured_output(
            DiagnosisEvaluation
        )

        self.llm_breaker = CircuitBreaker(
            failure_threshold=3,
            recovery_timeout=30,
        )

    def evaluate(
        self,
        investigation: dict,
        retrieval_context: str,
        diagnosis: dict,
    ) -> DiagnosisEvaluation:

        system_prompt = """
            You are an independent evaluator of AI-generated
            incident diagnoses.

            Your job is to evaluate the quality of a diagnosis,
            not to produce a new diagnosis.

            Evaluate five dimensions:

            1. Evidence grounding:
            Are root-cause claims supported by current evidence?

            2. Logical consistency:
            Does the reasoning follow from the observations?

            3. Retrieval usage:
            Is historical information used as supporting context
            rather than proof of the current incident?

            4. Confidence calibration:
            Is the reported confidence justified?

            5. Completeness:
            Are important unknowns and missing evidence acknowledged?

            Important rules:

            - Never assume that a diagnosis is correct simply because
            its confidence score is high.
            - Do not treat historical incidents as current evidence.
            - Penalize unsupported causal conclusions.
            - A diagnosis with no sufficient evidence should not
            be accepted as confirmed.
            - Explain each score.
            - Return a structured evaluation.
            """

        user_prompt = f"""
            CURRENT INVESTIGATION:
            {investigation}

            RETRIEVED CONTEXT:
            {retrieval_context}

            PROPOSED DIAGNOSIS:
            {diagnosis}

            Evaluate this diagnosis independently.
            """

        return reliable_llm_call(
            llm=self.llm,
            messages=[
            ("system", system_prompt),
            ("user", user_prompt),
        ],
            breaker=self.llm_breaker,
        )