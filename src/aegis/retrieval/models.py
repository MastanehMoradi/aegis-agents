from typing import Literal

from pydantic import BaseModel, Field


class RetrievalQuery(BaseModel):
    query: str = Field(min_length=3, max_length=300)

    source: Literal[
        "runbooks",
        "incident_memory",
        "both"
    ]

    purpose: str

    service_name: str | None = None

    top_k: int = Field(default=5, ge=1, le=10)


class RetrievalPlan(BaseModel):
    needs_retrieval: bool

    queries: list[RetrievalQuery] = Field(
        default_factory=list,
        max_length=3
    )

    rationale: str



class RetrievedItem(BaseModel):

    item_id: str

    source_type: Literal[
        "runbook",
        "incident_memory"
    ]

    content: str

    service_name: str

    relevance_score: float = Field(
        ge=0,
        le=1
    )

    metadata: dict = Field(
        default_factory=dict
    )