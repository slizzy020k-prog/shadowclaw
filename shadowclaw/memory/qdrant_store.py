"""Qdrant vector store — manages collections for conversations, scraped data, and knowledge."""

import logging
import uuid
import os
from typing import Any

from qdrant_client import QdrantClient
from qdrant_client.models import (
    Distance,
    PointStruct,
    VectorParams,
    Filter,
    FieldCondition,
    MatchValue,
)

logger = logging.getLogger("shadowclaw.memory")


class QdrantStore:
    """Interface to Qdrant vector database for semantic memory."""

    def __init__(self, host: str = "localhost", port: int = 6333, dimension: int = 384):
        self.dimension = dimension
        self._qdrant_connected = False
        self._chroma_client = None
        self.client = None

        # 1. Try Qdrant (Docker)
        try:
            self.client = QdrantClient(host=host, port=port, timeout=5)
            # Test connection
            self.client.get_collections()
            self._qdrant_connected = True
            logger.info(f"Connected to Qdrant at {host}:{port}")
        except Exception as e:
            logger.warning(f"Could not connect to Qdrant at {host}:{port}: {e}")
            
            # 2. Fallback to ChromaDB (Local File)
            try:
                import chromadb
                from chromadb.config import Settings
                chroma_path = os.path.expanduser("~/.shadowclaw/chroma")
                os.makedirs(chroma_path, exist_ok=True)
                self._chroma_client = chromadb.PersistentClient(path=chroma_path)
                logger.info(f"Using ChromaDB fallback (Local) at {chroma_path}")
            except ImportError:
                logger.error("ChromaDB not installed. Run: pip install chromadb")
            except Exception as e2:
                logger.error(f"ChromaDB initialization failed: {e2}")

    @property
    def is_connected(self) -> bool:
        return self._qdrant_connected or self._chroma_client is not None

    def ensure_collection(self, collection_name: str):
        """Create collection if it doesn't exist (works for both Qdrant and Chroma)."""
        if not self.is_connected:
            return

        if self._qdrant_connected:
            existing = [c.name for c in self.client.get_collections().collections]
            if collection_name not in existing:
                self.client.create_collection(
                    collection_name=collection_name,
                    vectors_config=VectorParams(
                        size=self.dimension,
                        distance=Distance.COSINE,
                    ),
                )
                logger.info(f"Created Qdrant collection: {collection_name}")
        else:
            # Chroma logic
            self._chroma_client.get_or_create_collection(
                name=collection_name,
                metadata={"hnsw:space": "cosine"}
            )

    def upsert(
        self,
        collection_name: str,
        vector: list[float],
        payload: dict[str, Any],
        point_id: str | None = None,
    ) -> str:
        """Insert or update a vector with metadata payload."""
        if not self.is_connected:
            return ""
        self.ensure_collection(collection_name)
        pid = point_id or str(uuid.uuid4())

        if self._qdrant_connected:
            self.client.upsert(
                collection_name=collection_name,
                points=[PointStruct(id=pid, vector=vector, payload=payload)],
            )
        else:
            # Chroma upsert
            coll = self._chroma_client.get_collection(collection_name)
            # Chroma metadata must be simple types
            cleaned_metadata = {k: str(v) if isinstance(v, (dict, list)) else v for k, v in payload.items()}
            # Store primary text as a document for Chroma searches
            doc = payload.get("text", "")
            coll.add(
                ids=[pid],
                embeddings=[vector],
                metadatas=[cleaned_metadata],
                documents=[doc] if doc else None
            )
        return pid

    def search(
        self,
        collection_name: str,
        query_vector: list[float],
        top_k: int = 5,
        score_threshold: float = 0.5,
        filters: dict[str, Any] | None = None,
    ) -> list[dict[str, Any]]:
        """Search for similar vectors. Returns list of {id, score, payload}."""
        if not self.is_connected:
            return []
        self.ensure_collection(collection_name)

        if self._qdrant_connected:
            query_filter = None
            if filters:
                conditions = [
                    FieldCondition(key=k, match=MatchValue(value=v))
                    for k, v in filters.items()
                ]
                query_filter = Filter(must=conditions)

            results = self.client.query_points(
                collection_name=collection_name,
                query=query_vector,
                limit=top_k,
                score_threshold=score_threshold,
                query_filter=query_filter,
            )

            return [
                {"id": str(r.id), "score": r.score, "payload": r.payload}
                for r in results.points
            ]
        else:
            # Chroma search
            coll = self._chroma_client.get_collection(collection_name)
            # Chroma doesn't have a direct score threshold in the query call
            # And distance is squared L2 path by default if not set to cosine.
            # We set cosine in ensure_collection.
            results = coll.query(
                query_embeddings=[query_vector],
                n_results=top_k,
                # where=filters # TODO map filters if needed
            )
            
            output = []
            if results["ids"] and results["ids"][0]:
                for i in range(len(results["ids"][0])):
                    dist = results["distances"][0][i]
                    # Convert distance to score (Chromadb cosine distance is 1 - similarity)
                    score = 1.0 - dist
                    if score >= score_threshold:
                        output.append({
                            "id": results["ids"][0][i],
                            "score": score,
                            "payload": results["metadatas"][0][i],
                        })
            return output

    def delete(self, collection_name: str, point_ids: list[str]):
        """Delete points by ID."""
        if not self.is_connected:
            return
        if self._qdrant_connected:
            self.client.delete(
                collection_name=collection_name,
                points_selector=point_ids,
            )
        else:
            coll = self._chroma_client.get_collection(collection_name)
            coll.delete(ids=point_ids)

    def count(self, collection_name: str) -> int:
        """Get number of points in a collection."""
        if not self.is_connected:
            return 0
        self.ensure_collection(collection_name)
        if self._qdrant_connected:
            info = self.client.get_collection(collection_name)
            return info.points_count or 0
        else:
            return self._chroma_client.get_collection(collection_name).count()
