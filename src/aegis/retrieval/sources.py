"""Retrieval sources: vector (runbooks), graph (service dependencies), structured (history)."""

import math
import re
from collections import Counter
from dataclasses import dataclass, field
from typing import Protocol

from aegis.memory.store import IncidentMemoryStore
from aegis.retrieval.models import RetrievalFilters, RetrievedItem, SourceName

_TOKEN = re.compile(r"[a-z0-9]+")
_STOPWORDS = frozenset(
    "a an and are as at be by for from in is it of on or the to with".split()
)


def _tokens(text: str) -> list[str]:
    return [token for token in _TOKEN.findall(text.lower()) if token not in _STOPWORDS]


class RetrievalSource(Protocol):
    name: SourceName

    def search(
        self,
        query: str,
        filters: RetrievalFilters,
        top_k: int,
    ) -> list[RetrievedItem]: ...


@dataclass(frozen=True)
class Document:
    doc_id: str
    title: str
    content: str
    service_name: str | None = None
    tenant_id: str | None = None


class VectorIndex:
    """Cosine similarity over term-frequency vectors.

    A dependency-free stand-in for an embedding index; the interface matches
    what a pgvector/OpenSearch-backed implementation would expose.
    """

    name: SourceName = "runbooks"

    def __init__(self, documents: list[Document] | None = None):
        self._documents: list[tuple[Document, Counter, float]] = []
        for document in documents or []:
            self.add(document)

    def add(self, document: Document) -> None:
        vector = Counter(_tokens(f"{document.title} {document.content}"))
        norm = math.sqrt(sum(count * count for count in vector.values()))
        self._documents.append((document, vector, norm))

    def search(
        self,
        query: str,
        filters: RetrievalFilters,
        top_k: int,
    ) -> list[RetrievedItem]:
        query_vector = Counter(_tokens(query))
        query_norm = math.sqrt(sum(count * count for count in query_vector.values()))
        if not query_norm:
            return []

        scored = []
        for document, vector, norm in self._documents:
            if document.tenant_id not in (None, filters.tenant_id):
                continue
            if document.service_name not in (None, filters.service_name):
                continue

            dot = sum(count * vector[token] for token, count in query_vector.items())
            score = dot / (query_norm * norm) if norm else 0.0
            if score > 0:
                scored.append((score, document))

        scored.sort(key=lambda item: item[0], reverse=True)

        return [
            RetrievedItem(
                item_id=document.doc_id,
                source=self.name,
                title=document.title,
                content=document.content,
                service_name=document.service_name,
                relevance_score=round(min(score, 1.0), 4),
            )
            for score, document in scored[:top_k]
        ]


@dataclass(frozen=True)
class Dependency:
    target: str
    relation: str
    description: str


@dataclass
class ServiceGraph:
    """Service dependency graph; answers 'what does this service depend on?'."""

    name: SourceName = "service_graph"
    edges: dict[str, list[Dependency]] = field(default_factory=dict)

    def search(
        self,
        query: str,
        filters: RetrievalFilters,
        top_k: int,
    ) -> list[RetrievedItem]:
        query_tokens = set(_tokens(query))
        items = []

        for dependency in self.edges.get(filters.service_name, []):
            dependency_tokens = set(_tokens(f"{dependency.target} {dependency.description}"))
            overlap = (
                len(query_tokens & dependency_tokens) / len(query_tokens)
                if query_tokens
                else 0.0
            )
            # Direct dependencies are always useful context; overlap raises the score.
            score = min(1.0, 0.5 + 0.5 * overlap)

            items.append(
                RetrievedItem(
                    item_id=f"dep:{filters.service_name}->{dependency.target}",
                    source=self.name,
                    title=f"{filters.service_name} {dependency.relation} {dependency.target}",
                    content=dependency.description,
                    service_name=filters.service_name,
                    relevance_score=round(score, 4),
                    metadata={"target": dependency.target, "relation": dependency.relation},
                )
            )

        items.sort(key=lambda item: item.relevance_score, reverse=True)
        return items[:top_k]


class IncidentHistorySource:
    """Structured source over resolved incidents in the memory store."""

    name: SourceName = "incident_history"

    def __init__(self, store: IncidentMemoryStore):
        self.store = store

    def search(
        self,
        query: str,
        filters: RetrievalFilters,
        top_k: int,
    ) -> list[RetrievedItem]:
        return [
            RetrievedItem(
                item_id=f"memory:{memory.incident_id}",
                source=self.name,
                title=f"Historical incident {memory.incident_id}",
                content=(
                    f"Symptoms: {'; '.join(memory.symptoms)}\n"
                    f"Root cause: {memory.root_cause}\n"
                    f"Remediation: {'; '.join(memory.remediation)}\n"
                    f"Outcome: {memory.outcome}"
                ),
                service_name=memory.service_name,
                relevance_score=round(score, 4),
                metadata={"incident_id": memory.incident_id},
            )
            for score, memory in self.store.search(
                filters.tenant_id,
                filters.service_name,
                query,
                limit=top_k,
            )
        ]
