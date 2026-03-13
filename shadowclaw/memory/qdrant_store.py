"""Qdrant vector store — manages collections for conversations, scraped data, and knowledge."""

import logging
import uuid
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
        self._connected = False
        try:
            self.client = QdrantClient(host=host, port=port, timeout=10)
            # Test connection
            self.client.get_collections()
            self._connected = True
            logger.info(f"Connected to Qdrant at {host}:{port}")
        except Exception as e:
            logger.warning(f"Could not connect to Qdrant at {host}:{port}: {e}")
            logger.warning("Memory will fall back to SQLite only. Start Qdrant with: docker compose up -d")
            self.client = None

    @property
    def is_connected(self) -> bool:
        return self._connected and self.client is not None

    def ensure_collection(self, collection_name: str):
        """Create collection if it doesn't exist."""
        if not self.is_connected:
            return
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
        self.client.upsert(
            collection_name=collection_name,
            points=[
                PointStruct(
                    id=pid,
                    vector=vector,
                    payload=payload,
                )
            ],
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
            {
                "id": str(r.id),
                "score": r.score,
                "payload": r.payload,
            }
            for r in results.points
        ]

    def delete(self, collection_name: str, point_ids: list[str]):
        """Delete points by ID."""
        if not self.is_connected:
            return
        self.client.delete(
            collection_name=collection_name,
            points_selector=point_ids,
        )

    def count(self, collection_name: str) -> int:
        """Get number of points in a collection."""
        if not self.is_connected:
            return 0
        self.ensure_collection(collection_name)
        info = self.client.get_collection(collection_name)
        return info.points_count or 0
