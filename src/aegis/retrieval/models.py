from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

SourceName = Literal["runbooks", "service_graph", "incident_history"]


class RetrievalQuery(BaseModel):
    query: str = Field(min_length=3, max_length=300)
    sources: list[SourceName] = Field(min_length=1)
    purpose: str
    top_k: int = Field(default=5, ge=1, le=10)


class RetrievalPlan(BaseModel):
    needs_retrieval: bool
    queries: list[RetrievalQuery] = Field(default_factory=list, max_length=3)
    rationale: str


class RetrievalFilters(BaseModel):
    """Trusted filters from workflow state; never taken from LLM output."""

    model_config = ConfigDict(frozen=True)

    tenant_id: str
    service_name: str


class RetrievedItem(BaseModel):
    item_id: str
    source: SourceName
    title: str
    content: str
    # None means the item applies to every service (e.g. a generic runbook).
    service_name: str | None = None
    relevance_score: float = Field(ge=0, le=1)
    metadata: dict[str, Any] = Field(default_factory=dict)


class RetrievalEvaluation(BaseModel):
    decision: Literal["proceed", "retry", "proceed_with_warning"]
    total_results: int = 0
    relevant_item_ids: list[str] = Field(default_factory=list)
    rejected_item_ids: list[str] = Field(default_factory=list)
    average_relevance: float = Field(default=0.0, ge=0, le=1)
    reasons: list[str] = Field(default_factory=list)
