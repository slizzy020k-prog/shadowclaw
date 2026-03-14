"""Shared utility functions."""

import hashlib
import json
import time
from datetime import datetime, timezone
from typing import Any


def timestamp_now() -> str:
    """ISO 8601 timestamp in UTC."""
    return datetime.now(timezone.utc).isoformat()


def unix_now() -> float:
    """Unix timestamp."""
    return time.time()


def hash_text(text: str) -> str:
    """SHA-256 hash of text, useful as vector IDs."""
    return hashlib.sha256(text.encode()).hexdigest()[:32]


def truncate(text: str, max_len: int = 2000) -> str:
    """Truncate text with ellipsis."""
    if len(text) <= max_len:
        return text
    return text[:max_len - 3] + "..."


def safe_json(obj: Any) -> str:
    """JSON serialize with fallback."""
    try:
        return json.dumps(obj, indent=2, default=str)
    except Exception:
        return str(obj)


def check_server_health(url: str, timeout: float = 1.0) -> bool:
    """Check if a server is reachable via GET request."""
    import http.client
    from urllib.parse import urlparse
    
    try:
        parsed = urlparse(url)
        conn = http.client.HTTPConnection(parsed.netloc, timeout=timeout)
        conn.request("GET", parsed.path or "/")
        res = conn.getresponse()
        return res.status < 500
    except Exception:
        return False


def chunk_text(text: str, chunk_size: int = 500, overlap: int = 50) -> list[str]:
    """Split text into overlapping chunks for embedding."""
    if len(text) <= chunk_size:
        return [text]
    
    chunks = []
    start = 0
    while start < len(text):
        end = start + chunk_size
        chunk = text[start:end]
        if chunk.strip():
            chunks.append(chunk)
        start = end - overlap
    
    return chunks
