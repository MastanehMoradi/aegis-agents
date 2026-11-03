from typing import Literal

from pydantic import BaseModel, Field


class EvaluationDimension(BaseModel):
    score: int = Field(ge=1, le=5)
    explanation: str


class DiagnosisEvaluation(BaseModel):

    evidence_grounding: EvaluationDimension

    logical_consistency: EvaluationDimension

    retrieval_usage: EvaluationDimension

    confidence_calibration: EvaluationDimension

    completeness: EvaluationDimension

    overall_score: float = Field(ge=1, le=5)

    decision: Literal[
        "accept",
        "revise",
        "reject",
    ]

    issues: list[str] = Field(default_factory=list)

    recommendations: list[str] = Field(default_factory=list)





#  Dimension	What it checks
# Evidence grounding	Are conclusions supported by current evidence?
# Logical consistency	Does the conclusion follow from the observations?
# Retrieval usage	Is runbook/history used appropriately?
# Confidence calibration	Is confidence justified by available evidence?
# Completeness	Are important unknowns acknowledged?