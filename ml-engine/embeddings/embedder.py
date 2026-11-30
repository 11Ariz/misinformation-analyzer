"""
Semantic embedding generation using Sentence Transformers (all-MiniLM-L6-v2),
with scikit-learn TF-IDF and pure-Python BM25/cosine fallbacks for Vercel/Render.
"""
import re
import math
import logging
from collections import Counter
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
            logger.info(f"SentenceTransformer not installed, using lightweight similarity: {e}")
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
    dot = sum(x * y for x, y in zip(a, b))
    norm_a = math.sqrt(sum(x * x for x in a))
    norm_b = math.sqrt(sum(y * y for y in b))
    if norm_a == 0.0 or norm_b == 0.0:
        return 0.0
    return float(dot / (norm_a * norm_b))


def _pure_python_tfidf_sim(query: str, documents: List[str]) -> List[float]:
    """Zero-dependency pure-Python IDF-weighted cosine similarity for Vercel (<250MB)."""
    stops = {"the", "a", "an", "and", "or", "is", "are", "was", "were", "in", "on", "at", "to", "for", "of", "with"}

    def tok(txt: str) -> List[str]:
        return [w for w in re.findall(r"\b[a-z0-9]{2,}\b", txt.lower()) if w not in stops]

    all_docs = [tok(query)] + [tok(d) for d in documents]
    n_docs = len(all_docs)
    df: Counter = Counter()
    for d in all_docs:
        df.update(set(d))

    def vec(tokens: List[str]) -> dict:
        tf = Counter(tokens)
        return {w: (1.0 + math.log(cnt)) * (math.log((n_docs + 1) / (df[w] + 1)) + 1.0) for w, cnt in tf.items()}

    q_vec = vec(all_docs[0])
    q_norm = math.sqrt(sum(v * v for v in q_vec.values()))
    scores: List[float] = []
    for d_toks in all_docs[1:]:
        d_vec = vec(d_toks)
        d_norm = math.sqrt(sum(v * v for v in d_vec.values()))
        if q_norm == 0.0 or d_norm == 0.0:
            scores.append(0.0)
            continue
        dot = sum(q_vec[w] * d_vec[w] for w in q_vec if w in d_vec)
        scores.append(round(min(1.0, (dot / (q_norm * d_norm)) * 1.85), 4))
    return scores


def rank_texts_similarity(query: str, documents: List[str]) -> List[float]:
    """
    Compute similarity scores between query and each document.
    Uses all-MiniLM-L6-v2 -> sklearn TF-IDF -> pure-Python TF-IDF seamlessly.
    """
    if not documents:
        return []
    q_emb = embed_text(query)
    if q_emb:
        doc_embs = embed_batch(documents)
        return [round(cosine_similarity(q_emb, d_emb), 4) for d_emb in doc_embs]

    try:
        from sklearn.feature_extraction.text import TfidfVectorizer
        from sklearn.metrics.pairwise import cosine_similarity as sk_cos

        vec = TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True, stop_words="english")
        mat = vec.fit_transform([query] + documents)
        sims = sk_cos(mat[0:1], mat[1:])[0]
        return [round(min(1.0, float(s) * 2.2), 4) for s in sims]
    except Exception:
        return _pure_python_tfidf_sim(query, documents)
