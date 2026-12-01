from pydantic import BaseModel, ConfigDict


class DiagnosisJudgeResult(BaseModel):

    model_config = ConfigDict(
        extra="forbid"
    )

    correct: bool

    score: float

    evidence_supported: bool

    explanation: str