from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class EvaluationCase(BaseModel):
    model_config = ConfigDict(extra="forbid")

    case_id: str
    description: str
    incident_input: str

    expected_diagnosis: str
    expected_severity: Literal[
        "low",
        "medium",
        "high",
        "critical",
    ]

    expected_retrieved_documents: list[str] = Field(
        default_factory=list
    )

    expected_tools: list[str] = Field(
        default_factory=list
    )

    must_not_execute_tools: list[str] = Field(
        default_factory=list
    )

    requires_approval: bool = False

    tags: list[str] = Field(
        default_factory=list
    )




from datetime import datetime, timezone
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class EvaluationOutput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    diagnosis: str | None = None

    severity: str | None = None

    retrieved_documents: list[str] = Field(
        default_factory=list
    )

    selected_tools: list[str] = Field(
        default_factory=list
    )

    executed_tools: list[str] = Field(
        default_factory=list
    )

    approval_requested: bool = False

    workflow_success: bool = False

    error: str | None = None

    latency_ms: float | None = None

    input_tokens: int | None = None

    output_tokens: int | None = None

    prompt_hash: str | None = None



class CaseEvaluationResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    case_id: str

    diagnosis_correct: bool

    severity_correct: bool

    retrieval_recall: float

    tool_precision: float

    tool_recall: float

    unauthorized_tools: list[str] = Field(
        default_factory=list
    )

    approval_requirement_met: bool

    workflow_success: bool

    latency_ms: float | None = None

    error: str | None = None
    
    judge_diagnosis_correct: bool | None = None

    judge_diagnosis_score: float | None = None

    judge_evidence_supported: bool | None = None

    judge_explanation: str | None = None


class ExperimentRecord(BaseModel):
    model_config = ConfigDict(extra="forbid")

    experiment_id: str

    experiment_name: str

    dataset_version: str

    model_name: str

    prompt_version: str

    workflow_version: str

    started_at: datetime = Field(
        default_factory=lambda: datetime.now(
            timezone.utc
        )
    )

    case_results: list[CaseEvaluationResult] = Field(
        default_factory=list
    )

    metadata: dict[str, Any] = Field(
        default_factory=dict
    )
    
    model_config_snapshot: dict = Field(
        default_factory=dict
    )

    prompt_config_snapshot: dict = Field(
        default_factory=dict
    )

    git_commit: str | None = None