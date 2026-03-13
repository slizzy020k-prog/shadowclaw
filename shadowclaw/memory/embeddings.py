"""Embedding engine — generates vectors using a local sentence-transformers model (free, no API)."""

import logging
import os
from typing import Any

logger = logging.getLogger("shadowclaw.memory")

# Lazy-loaded to avoid slow import at startup
_model = None
_model_name = None
_load_failed = False


def _load_model(model_name: str):
    """Lazy-load the sentence-transformers model. Tries local cache first, then network."""
    global _model, _model_name, _load_failed
    if _model is not None and _model_name == model_name:
        return _model
    if _load_failed:
        return None

    try:
        from sentence_transformers import SentenceTransformer

        # Suppress noisy HF warnings
        os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")
        os.environ.setdefault("HF_HUB_DISABLE_TELEMETRY", "1")

        logger.info(f"Loading embedding model: {model_name}...")

        # Try 1: Load from local cache only (no network)
        try:
            _model = SentenceTransformer(model_name, local_files_only=True)
            _model_name = model_name
            logger.info(f"Embedding model loaded from cache: {model_name}")
            return _model
        except Exception:
            pass

        # Try 2: Download from HuggingFace
        try:
            _model = SentenceTransformer(model_name)
            _model_name = model_name
            logger.info(f"Embedding model downloaded and loaded: {model_name}")
            return _model
        except Exception as e:
            logger.warning(f"Network download failed for {model_name}: {e}")

        # Try 3: Fallback — use a tiny model that might be cached
        fallback = "paraphrase-MiniLM-L3-v2"
        try:
            _model = SentenceTransformer(fallback, local_files_only=True)
            _model_name = fallback
            logger.info(f"Loaded fallback embedding model: {fallback}")
            return _model
        except Exception:
            pass

        # All attempts failed
        logger.error(f"Could not load any embedding model. RAG will be disabled.")
        _load_failed = True
        return None

    except ImportError:
        logger.error("sentence-transformers not installed. Run: pip install sentence-transformers")
        _load_failed = True
        return None


def embed_text(text: str, model_name: str = "all-MiniLM-L6-v2") -> list[float]:
    """Generate embedding vector for a single text. Returns empty list on failure."""
    model = _load_model(model_name)
    if model is None:
        return []
    try:
        embedding = model.encode(text, show_progress_bar=False)
        return embedding.tolist()
    except Exception as e:
        logger.warning(f"Embedding failed: {e}")
        return []


def embed_texts(texts: list[str], model_name: str = "all-MiniLM-L6-v2") -> list[list[float]]:
    """Generate embedding vectors for multiple texts (batched)."""
    model = _load_model(model_name)
    if model is None:
        return [[] for _ in texts]
    try:
        embeddings = model.encode(texts, show_progress_bar=False, batch_size=32)
        return [e.tolist() for e in embeddings]
    except Exception as e:
        logger.warning(f"Batch embedding failed: {e}")
        return [[] for _ in texts]


def get_dimension(model_name: str = "all-MiniLM-L6-v2") -> int:
    """Get the embedding dimension for the model."""
    model = _load_model(model_name)
    if model is None:
        return 384  # default dimension for MiniLM
    return model.get_sentence_embedding_dimension()


def is_available() -> bool:
    """Check if embeddings are available."""
    return not _load_failed and _model is not None
