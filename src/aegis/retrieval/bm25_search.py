class BM25Search:

    def __init__(self, documents):
        # Build the index once.
        ...

    def search(
        self,
        query: str,
        filters: dict,
        top_k: int = 20,
    ) -> list[dict]:
        # Search indexed documents.
        # Apply metadata filters.
        # Return normalized documents.
        ...