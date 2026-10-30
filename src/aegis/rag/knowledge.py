
import json
import math

from pathlib import Path
from typing import Any

from openai import OpenAI


PROJECT_ROOT = Path(__file__).resolve().parents[3]
DOCUMENT_DIR = PROJECT_ROOT / "knowledge_base"
INDEX_PATH = PROJECT_ROOT / "rag_index.json"

EMBEDDING_MODEL = "text-embedding-3-small"



def extract_metadata(source: str) -> dict[str, str]:
    path = Path(source)
    filename = path.stem.lower()

    if "database-pool" in filename:
        service = "payment-service"
        topic = "database"
    elif "deployment-errors" in filename:
        service = "all"
        topic = "deployment"
    else:
        service = "all"
        topic = "general"

    return {
        "document_type": "runbook",
        "service": service,
        "topic": topic,
    }





def load_documents() -> list[dict[str, str]]:
    documents = []

    for path in sorted(DOCUMENT_DIR.rglob("*.md")):
        text = path.read_text(encoding="utf-8")

        documents.append({
            "source": str(path.relative_to(PROJECT_ROOT)),
            "text": text,
        })

    return documents


def chunk_text(
    text: str,
    max_chars: int = 1000,
) -> list[str]:
    paragraphs = [
        paragraph.strip()
        for paragraph in text.split("\n\n")
        if paragraph.strip()
    ]

    chunks: list[str] = []
    current = ""

    for paragraph in paragraphs:
        candidate = (
            f"{current}\n\n{paragraph}"
            if current
            else paragraph
        )

        if current and len(candidate) > max_chars:
            chunks.append(current)
            current = paragraph
        else:
            current = candidate

    if current:
        chunks.append(current)

    return chunks


def embed_texts(
    client: OpenAI,
    texts: list[str],
) -> list[list[float]]:
    if not texts:
        return []

    response = client.embeddings.create(
        model=EMBEDDING_MODEL,
        input=texts,
    )

    # Match each vector to its original input position.
    ordered = sorted(response.data, key=lambda item: item.index)

    return [item.embedding for item in ordered]


def build_index(client: OpenAI) -> int:
    chunks: list[dict[str, Any]] = []

    for document in load_documents():
        for chunk_number, chunk in enumerate(
            chunk_text(document["text"])
        ):
            chunks.append({
            "source": document["source"],
            "chunk_number": chunk_number,
            "text": chunk,
            "metadata": extract_metadata(document["source"]),
            })

    if not chunks:
        raise RuntimeError(
            f"No Markdown documents found in {DOCUMENT_DIR}"
        )

    vectors = embed_texts(
        client,
        [chunk["text"] for chunk in chunks],
    )

    for chunk, vector in zip(chunks, vectors):
        chunk["embedding"] = vector

    INDEX_PATH.write_text(
        json.dumps(chunks),
        encoding="utf-8",
    )

    return len(chunks)


def cosine_similarity(
    a: list[float],
    b: list[float],
) -> float:
    dot_product = sum(x * y for x, y in zip(a, b))
    norm_a = math.sqrt(sum(x * x for x in a))
    norm_b = math.sqrt(sum(y * y for y in b))

    if norm_a == 0 or norm_b == 0:
        return 0.0

    return dot_product / (norm_a * norm_b)


def search(
    client: OpenAI,
    query: str,
    top_k: int = 3,
) -> list[dict[str, Any]]:
    if not 1 <= top_k <= 20:
        raise ValueError("top_k must be between 1 and 20")

    if not INDEX_PATH.exists():
        raise FileNotFoundError(
            "RAG index not found. Run build_index.py first."
        )

    chunks = json.loads(
        INDEX_PATH.read_text(encoding="utf-8")
    )

    query_vector = embed_texts(client, [query])[0]

    ranked = []

    for chunk in chunks:
        score = cosine_similarity(
            query_vector,
            chunk["embedding"],
        )

        ranked.append({
            "source": chunk["source"],
            "chunk_number": chunk["chunk_number"],
            "text": chunk["text"],
            "score": score,
        })

    ranked.sort(
        key=lambda item: item["score"],
        reverse=True,
    )

    return ranked[:top_k]
