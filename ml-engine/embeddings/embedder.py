"""
Semantic embedding generation using Sentence Transformers (all-MiniLM-L6-v2),
with a fast scikit-learn TF-IDF fallback for 512MB free-tier cloud environments.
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
            logger.info(f"SentenceTransformer not installed, using lightweight TF-IDF similarity: {e}")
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


def rank_texts_similarity(query: str, documents: List[str]) -> List[float]:
    """
    Compute similarity scores between query and each document.
    Uses all-MiniLM-L6-v2 when available, or TF-IDF (word + char_wb) in Cloud-Lite mode.
    """
    if not documents:
        return []
    q_emb = embed_text(query)
    if q_emb:
        doc_embs = embed_batch(documents)
        return [round(cosine_similarity(q_emb, d_emb), 4) for d_emb in doc_embs]

    # Lightweight TF-IDF cosine fallback (< 10 MB RAM)
    try:
        from sklearn.feature_extraction.text import TfidfVectorizer
        from sklearn.metrics.pairwise import cosine_similarity as sk_cos

        vec = TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True, stop_words="english")
        mat = vec.fit_transform([query] + documents)
        sims = sk_cos(mat[0:1], mat[1:])[0]
        # Scale sparse TF-IDF similarity into the dense 0..1 relevance range
        return [round(min(1.0, float(s) * 2.2), 4) for s in sims]
    except Exception:
        return [0.0 for _ in documents]
