"""
Semantic embedding generation using Sentence Transformers (all-MiniLM-L6-v2).
Used for semantic similarity search (FR-06) and evidence relevance ranking.
"""
import logging
import numpy as np
from typing import List

logger = logging.getLogger(__name__)
_model = None
_unavailable = False


def get_model():
    global _model, _unavailable
    if _unavailable:
        return None
    if _model is None:
        try:
            from sentence_transformers import SentenceTransformer
            logger.info("Loading sentence-transformers model: all-MiniLM-L6-v2")
            _model = SentenceTransformer("all-MiniLM-L6-v2")
        except Exception as e:
            logger.warning(f"SentenceTransformer unavailable, using lexical fallback: {e}")
            _unavailable = True
            return None
    return _model


def embed_text(text: str) -> List[float]:
    model = get_model()
    if model is None:
        return []
    embedding = model.encode(text[:1000], normalize_embeddings=True)
    return embedding.tolist()


def embed_batch(texts: List[str]) -> List[List[float]]:
    model = get_model()
    if model is None or not texts:
        return [[] for _ in texts]
    embeddings = model.encode([t[:1000] for t in texts], normalize_embeddings=True)
    return [e.tolist() for e in embeddings]


def cosine_similarity(a: List[float], b: List[float]) -> float:
    if not a or not b or len(a) != len(b):
        return 0.0
    a_arr = np.array(a, dtype=float)
    b_arr = np.array(b, dtype=float)
    denom = float(np.linalg.norm(a_arr) * np.linalg.norm(b_arr))
    if denom == 0.0:
        return 0.0
    return float(np.dot(a_arr, b_arr) / denom)
