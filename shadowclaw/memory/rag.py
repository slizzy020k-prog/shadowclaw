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

    def upsert_document(
        self,
        text: str,
        metadata: dict[str, Any],
        collection_name: str = "shadowclaw_general",
        chunk_size: int = 2000,
        chunk_overlap: int = 200,
    ):
        """Chunk a large document and store all pieces in RAG."""
        chunks = []
        if len(text) <= chunk_size:
            chunks = [text]
        else:
            # Simple character-based chunking with overlap
            for i in range(0, len(text), chunk_size - chunk_overlap):
                chunks.append(text[i : i + chunk_size])

        logger.info(f"Ingesting document into {len(chunks)} chunks...")
        for i, chunk in enumerate(chunks):
            # Add chunk index to metadata
            chunk_metadata = {**metadata, "chunk": i, "total_chunks": len(chunks)}
            self.store(text=chunk, collection=collection_name, metadata=chunk_metadata)

    def retrieve(
        self,
        query: str,
        collections: list[str] | None = None,
        top_k: int | None = None,
        filters: dict[str, Any] | None = None,
        use_hybrid: bool = True,
        rerank: bool = True,
    ) -> list[dict[str, Any]]:
        """
        Retrieve relevant context for a query.
        Hybrid mode: Searches FTS5 (SQLite) + Vector (Qdrant).
        Rerank mode: Rescores top-20 results using a local Cross-Encoder.
        """
        k = top_k or self.top_k
        fetch_k = k * 4 if rerank else k  # Fetch more for reranking
        
        all_results = []
        seen_texts = set()

        # ── 1. Vector Search (Qdrant) ─────────────────────────
        if self.qdrant.is_connected:
            query_vector = embed_text(query, self.embedding_model)
            if query_vector:
                collections = collections or ["shadowclaw_general", "shadowclaw_pentest"]
                for collection in collections:
                    try:
                        results = self.qdrant.search(
                            collection_name=collection,
                            query_vector=query_vector,
                            top_k=fetch_k,
                            score_threshold=self.score_threshold,
                            filters=filters,
                        )
                        for r in results:
                            text = r.get("payload", {}).get("text", "")
                            if text and text not in seen_texts:
                                r["source"] = f"vector:{collection}"
                                r["content"] = text
                                all_results.append(r)
                                seen_texts.add(text)
                    except Exception as e:
                        logger.warning(f"Vector search failed on {collection}: {e}")

        # ── 2. Keyword Search (FTS5) ──────────────────────────
        if use_hybrid and hasattr(self.qdrant, "sqlite"): # Injected or available
             try:
                 # We use a bit broader search for FTS to catch keyword matches
                 fts_results = self.qdrant.sqlite.search_fts(query, limit=fetch_k)
                 for fr in fts_results:
                     text = fr.get("snippet", "") # Use snippet or full content if available
                     # FTS results usually have 'rank' (lower is better in SQLite FTS5)
                     # We normalize it to a 0-1 score roughly
                     score = max(0.0, 1.0 - (float(fr.get("rank", 0)) / 10.0))
                     if text and text not in seen_texts:
                         all_results.append({
                             "content": text,
                             "score": score,
                             "source": "fts5",
                             "payload": {"text": text, "session_id": fr.get("session_id")}
                         })
                         seen_texts.add(text)
             except Exception as e:
                 logger.warning(f"FTS5 search integration failed: {e}")

        if not all_results:
            return []

        # ── 3. Reranking (Cross-Encoder) ──────────────────────
        if rerank and len(all_results) > 1:
            try:
                reranker = Reranker()
                # Prepare pairs for reranking
                pairs = [(query, r["content"]) for r in all_results[:20]]
                scores = reranker.compute_scores(pairs)
                
                # Update scores and resort
                for i, score in enumerate(scores):
                    all_results[i]["score"] = float(score)
                    all_results[i]["source"] += " (reranked)"
                
                all_results.sort(key=lambda x: x["score"], reverse=True)
            except Exception as e:
                logger.warning(f"Reranking failed: {e}")
                # Fallback to score sorting
                all_results.sort(key=lambda x: x["score"], reverse=True)
        else:
            all_results.sort(key=lambda x: x["score"], reverse=True)

        return all_results[:k]

    def build_context(
        self,
        query: str,
        collections: list[str] | None = None,
    ) -> str:
        """
        Retrieve and format context using Hybrid + Reranking by default.
        """
        results = self.retrieve(query, collections, use_hybrid=True, rerank=True)
        if not results:
            return ""

        context_parts = []
        total_chars = 0

        for r in results:
            text = r.get("content", "") or r.get("payload", {}).get("text", "")
            source = r.get("source", "unknown")
            score = r.get("score", 0)

            if total_chars + len(text) > self.max_context_chars:
                text = truncate(text, self.max_context_chars - total_chars)

            entry = f"[Source: {source} | Score: {score:.2f}]\n{text}"
            context_parts.append(entry)
            total_chars += len(entry)

            if total_chars >= self.max_context_chars:
                break

        if not context_parts:
            return ""

        return (
            "\n\n── Retrieved Memory Context (Hybrid + Reranked) ──────────────\n"
            + "\n\n---\n\n".join(context_parts)
            + "\n── End Memory Context ────────────────────────\n"
        )

    def store_conversation_turn(
        self,
        user_msg: str,
        assistant_msg: str,
        session_id: str,
        collection: str = "shadowclaw_general",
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


class Reranker:
    """Local Cross-Encoder reranker using sentence-transformers."""
    
    _model = None
    _model_name = "cross-encoder/ms-marco-MiniLM-L-6-v2"

    def __init__(self):
        self._load_model()

    def _load_model(self):
        if Reranker._model is None:
            try:
                from sentence_transformers import CrossEncoder
                logger.info(f"Loading Cross-Encoder reranker: {self._model_name}...")
                Reranker._model = CrossEncoder(self._model_name, max_length=512)
            except Exception as e:
                logger.error(f"Failed to load Cross-Encoder: {e}")
                raise

    def compute_scores(self, pairs: list[tuple[str, str]]) -> list[float]:
        """Compute relevance scores for (query, text) pairs."""
        if not Reranker._model:
            return [0.0] * len(pairs)
        return Reranker._model.predict(pairs)
