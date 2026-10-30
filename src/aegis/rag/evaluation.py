
from dotenv import load_dotenv
from openai import OpenAI

from src.aegis.rag.retrieval import (
    retrieve_candidates,
    rerank_candidates,
)


def main() -> None:
    load_dotenv()
    client = OpenAI()

    test_cases = [
        {
            "query": "Why are database connections timing out?",
            "expected_source": "database-pool.md",
            "service": "payment-service",
        },
        {
            "query": "What should we check after a release causes 5xx errors?",
            "expected_source": "deployment-errors.md",
            "service": "payment-service",
        },
    ]

    hits_at_3 = 0

    for case in test_cases:
        candidates = retrieve_candidates(
            client=client,
            query=case["query"],
            service=case["service"],
            document_type="runbook",
            candidate_count=6,
        )

        results = rerank_candidates(
            query=case["query"],
            candidates=candidates,
            top_k=3,
        )

        found = any(
            case["expected_source"] in item["source"]
            for item in results
        )

        hits_at_3 += int(found)

        print(f"\nQuery: {case['query']}")
        print(f"Expected source: {case['expected_source']}")
        print(f"Hit in top 3: {found}")

        for rank, item in enumerate(results, start=1):
            print(f"  {rank}. {item['source']}")

    print(f"\nHits@3: {hits_at_3}/{len(test_cases)}")
    print(f"Recall@3 for this test set: "
          f"{hits_at_3 / len(test_cases):.2f}")


if __name__ == "__main__":
    main()





# Metric	What it measures
# Recall@k	How many relevant items were retrieved within the top k, relative to all known relevant items
# Precision@k	How many of the top k results are relevant
# MRR	How high the first relevant result ranks
# NDCG@k	Ranking quality when relevance has different grades
# Groundedness	Whether the generated answer's claims are supported by retrieved evidence



# How this would scale in an enterprise
# Our local implementation is deliberately simple. For a production-grade Aegis system, I'd consider:
# Vector database or vector-enabled search engine

# Store embeddings, chunk text, source identifiers, and metadata. Use an approximate nearest-neighbor index instead of scanning every vector.

# BM25 + vector search
# BM25 is a stronger lexical baseline than our term-overlap implementation. Combine its ranking with semantic retrieval, for example through RRF.


# Cross-encoder reranker
# Score each query-passage pair with a trained relevance model. Use it to reorder a manageable set of candidates before generation.

# Security and freshness
# Enforce access control before returning content, track document versions, remove stale chunks, and treat retrieved text as untrusted input.