"""RAG pipeline — retrieves relevant context from Qdrant and injects into prompts."""

import logging
from typing import Any

from .qdrant_store import QdrantStore
from .embeddings import embed_text
from ..utils.helpers import truncate

logger = logging.getLogger("shadowclaw.memory")


class RAGPipeline:
    """Retrieval-Augmented Generation pipeline using Qdrant."""

    def __init__(
        self,
        qdrant: QdrantStore,
        embedding_model: str = "all-MiniLM-L6-v2",
        top_k: int = 5,
        score_threshold: float = 0.5,
        max_context_tokens: int = 4000,
    ):
        self.qdrant = qdrant
        self.embedding_model = embedding_model
        self.top_k = top_k
        self.score_threshold = score_threshold
        self.max_context_chars = max_context_tokens * 4  # rough char estimate

    def store(
        self,
        text: str,
        collection: str,
        metadata: dict[str, Any] | None = None,
        point_id: str | None = None,
    ) -> str:
        """Embed and store text in Qdrant."""
        if not self.qdrant.is_connected:
            return ""
        vector = embed_text(text, self.embedding_model)
        if not vector:  # Embeddings unavailable
            return ""
        payload = {
            "text": text,
            **(metadata or {}),
        }
        return self.qdrant.upsert(
            collection_name=collection,
            vector=vector,
            payload=payload,
            point_id=point_id,
        )

    def retrieve(
        self,
        query: str,
        collections: list[str] | None = None,
        top_k: int | None = None,
        filters: dict[str, Any] | None = None,
    ) -> list[dict[str, Any]]:
        """
        Retrieve relevant context for a query.
        Searches across multiple collections and merges results by score.
        """
        if not self.qdrant.is_connected:
            return []

        k = top_k or self.top_k
        query_vector = embed_text(query, self.embedding_model)
        if not query_vector:  # Embeddings unavailable
            return []
        collections = collections or ["shadowclaw_conversations", "shadowclaw_scrapes", "shadowclaw_knowledge"]

        all_results = []
        for collection in collections:
            try:
                results = self.qdrant.search(
                    collection_name=collection,
                    query_vector=query_vector,
                    top_k=k,
                    score_threshold=self.score_threshold,
                    filters=filters,
                )
                for r in results:
                    r["source_collection"] = collection
                all_results.extend(results)
            except Exception as e:
                logger.warning(f"RAG search failed on {collection}: {e}")

        # Sort by score descending, take top-k overall
        all_results.sort(key=lambda x: x["score"], reverse=True)
        return all_results[:k]

    def build_context(
        self,
        query: str,
        collections: list[str] | None = None,
    ) -> str:
        """
        Retrieve and format context for injection into system prompt.
        Returns formatted string ready to append to prompt.
        """
        results = self.retrieve(query, collections)
        if not results:
            return ""

        context_parts = []
        total_chars = 0

        for r in results:
            text = r.get("payload", {}).get("text", "")
            source = r.get("source_collection", "unknown")
            score = r.get("score", 0)

            if total_chars + len(text) > self.max_context_chars:
                text = truncate(text, self.max_context_chars - total_chars)

            entry = f"[Source: {source} | Relevance: {score:.2f}]\n{text}"
            context_parts.append(entry)
            total_chars += len(entry)

            if total_chars >= self.max_context_chars:
                break

        if not context_parts:
            return ""

        return (
            "\n\n── Retrieved Memory Context ──────────────────\n"
            + "\n\n---\n\n".join(context_parts)
            + "\n── End Memory Context ────────────────────────\n"
        )

    def store_conversation_turn(
        self,
        user_msg: str,
        assistant_msg: str,
        session_id: str,
        collection: str = "shadowclaw_conversations",
    ):
        """Store a conversation turn for future retrieval."""
        combined = f"User: {user_msg}\nAssistant: {assistant_msg}"
        self.store(
            text=truncate(combined, 2000),
            collection=collection,
            metadata={
                "session_id": session_id,
                "type": "conversation",
            },
        )
