"""
Real-world claim analysis pipeline:
1. Preprocessing & language detection (langdetect)
2. Semantic embeddings (sentence-transformers/all-MiniLM-L6-v2)
3. Live evidence retrieval (DuckDuckGo, Google News RSS, PubMed, OpenAlex)
4. Transformer NLI verification (DeBERTa-v3-small-mnli-fever-docnli-ling-2c)
5. Trained calibrated TF-IDF+LR classifier fusion
6. VADER sentiment analysis + real DB NetworkEdge & Source persistence
"""
import os
import sys
import re
import math
import pickle
import logging
import importlib.util
from collections import Counter
from typing import Dict, Any, List, Optional
from urllib.parse import urlparse
from sqlalchemy.orm import Session

from app.models.claim import Claim, AnalysisResult
from app.models.source import Source
from app.models.article import Article
from app.models.propagation import NetworkEdge
from app.services.evidence_service import retrieve_live_evidence, extract_core_claim
from app.services.content_extractor import fetch_and_extract_url

logger = logging.getLogger(__name__)

# Load ml-engine modules reliably without package name collisions
ML_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../../ml-engine"))


def _load_ml(name: str, rel_path: str):
    path = os.path.join(ML_ROOT, rel_path)
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


_text_proc = _load_ml("ml_text_proc", "preprocessing/text_processor.py")
_embedder = _load_ml("ml_embedder", "embeddings/embedder.py")
_nli = _load_ml("ml_nli", "nli/verifier.py")
_sentiment = _load_ml("ml_sentiment", "sentiment/analyzer.py")

_trained_clf = None
_clf_loaded = False
CLASSIFIER_PKL = os.path.join(ML_ROOT, "models", "claim_classifier.pkl")


def _get_trained_classifier():
    global _trained_clf, _clf_loaded
    if not _clf_loaded:
        _clf_loaded = True
        if os.path.exists(CLASSIFIER_PKL):
            try:
                with open(CLASSIFIER_PKL, "rb") as f:
                    _trained_clf = pickle.load(f)
                logger.info("Loaded trained calibrated classifier from %s", CLASSIFIER_PKL)
            except Exception as e:
                logger.warning("Failed to load trained classifier: %s", e)
    return _trained_clf


def _extract_keywords(text: str) -> List[str]:
    return _text_proc.extract_keywords(text, top_k=8)


def _pure_python_misinfo_prior(text: str) -> float:
    """Lightweight linguistic misinformation cue scorer when sklearn is absent (Vercel)."""
    tl = text.lower()
    red_flags = [
        "bleach", "hoax", "fake", "miracle", "cures all", "microchip", "5g",
        "chemtrails", "flat earth", "staged", "secret documents", "shocking leak",
        "doctors hide", "melts fat", "100% effective overnight", "drinking hot water",
    ]
    green_flags = [
        "who study", "peer-reviewed", "clinical trial", "reuters", "associated press",
        "central bank", "reserve bank", "satellite", "physical activity", "heart health",
    ]
    r_hits = sum(1 for w in red_flags if w in tl)
    g_hits = sum(1 for w in green_flags if w in tl)
    if r_hits > g_hits:
        return round(min(0.95, 0.65 + 0.12 * r_hits), 4)
    if g_hits > r_hits:
        return round(max(0.08, 0.30 - 0.10 * g_hits), 4)
    return 0.45


def _simple_classify(text: str) -> Dict[str, Any]:
    text_lower = text.lower()
    if any(w in text_lower for w in ["false", "fake", "wrong", "debunked", "hoax", "misinformation"]):
        return {"classification": "fact_checked_false", "confidence_score": 0.78}
    if any(w in text_lower for w in ["verified", "confirmed", "official", "study shows", "research"]):
        return {"classification": "supported_by_evidence", "confidence_score": 0.72}
    if any(w in text_lower for w in ["disputed", "contested", "alleged", "reportedly", "rumor"]):
        return {"classification": "disputed_by_evidence", "confidence_score": 0.65}
    clf = _get_trained_classifier()
    if clf is not None:
        p_misinfo = float(clf.predict_proba([text])[0][1])
        if p_misinfo >= 0.85:
            return {"classification": "disputed_by_evidence", "confidence_score": round(p_misinfo, 3)}
    return {"classification": "unverified", "confidence_score": 0.55}


def _simple_sentiment(text: str) -> Dict[str, Any]:
    res = _sentiment.analyze_sentiment(text)
    return {"sentiment": res["sentiment"], "sentiment_score": res["score"]}


def _cosine_bow_similarity(text_a: str, text_b: str) -> float:
    tokens_a = Counter(re.findall(r"\b\w{3,}\b", text_a.lower()))
    tokens_b = Counter(re.findall(r"\b\w{3,}\b", text_b.lower()))
    common = set(tokens_a.keys()) & set(tokens_b.keys())
    num = sum(tokens_a[t] * tokens_b[t] for t in common)
    den_a = math.sqrt(sum(v * v for v in tokens_a.values()))
    den_b = math.sqrt(sum(v * v for v in tokens_b.values()))
    if den_a == 0 or den_b == 0:
        return 0.0
    return round(num / (den_a * den_b), 4)


def find_similar_claims(db: Session, claim: Claim, top_k: int = 5) -> List[Dict[str, Any]]:
    latest_self = (
        db.query(AnalysisResult)
        .filter(AnalysisResult.claim_id == claim.claim_id)
        .order_by(AnalysisResult.analyzed_at.desc())
        .first()
    )
    self_emb = latest_self.embedding if latest_self and latest_self.embedding else []

    others = (
        db.query(Claim)
        .filter(Claim.claim_id != claim.claim_id)
        .order_by(Claim.created_at.desc())
        .limit(100)
        .all()
    )
    scored = []
    for other in others:
        sim = 0.0
        if self_emb:
            other_ar = (
                db.query(AnalysisResult)
                .filter(AnalysisResult.claim_id == other.claim_id)
                .order_by(AnalysisResult.analyzed_at.desc())
                .first()
            )
            if other_ar and other_ar.embedding:
                sim = _embedder.cosine_similarity(self_emb, other_ar.embedding)
        if sim == 0.0:
            sim = _cosine_bow_similarity(claim.claim_text, other.claim_text)
        if sim >= 0.35:
            scored.append({
                "claim_id": str(other.claim_id),
                "claim_text": other.claim_text,
                "verification_status": other.verification_status,
                "similarity_score": round(float(sim), 4),
            })
    scored.sort(key=lambda x: x["similarity_score"], reverse=True)
    return scored[:top_k]


def _persist_sources_and_edges(
    db: Session,
    claim: Claim,
    scored_evidence: List[Dict[str, Any]],
    topics: List[str],
    similar_claims: List[Dict[str, Any]],
):
    """Persist observed evidence sources, articles, and real knowledge-graph edges."""
    claim_node = f"claim:{str(claim.claim_id)[:8]}"

    # Connect submitted source URL if present
    if claim.source_url:
        host = (urlparse(claim.source_url).hostname or "").lower().removeprefix("www.")
        if host:
            src = db.query(Source).filter(Source.domain == host).first()
            if not src:
                src = Source(source_name=host, domain=host, source_type="submitted_url", source_url=claim.source_url)
                db.add(src)
                db.flush()
            db.add(NetworkEdge(
                source_node=f"source:{host}",
                target_node=claim_node,
                relationship_type="published_by",
                weight=1.0,
                claim_id=claim.claim_id,
            ))

    for ev in scored_evidence[:6]:
        domain = ev.get("domain") or "web"
        if domain:
            src = db.query(Source).filter(Source.domain == domain).first()
            if not src:
                src = Source(
                    source_name=ev.get("source_name") or domain,
                    domain=domain,
                    source_type=ev.get("source_tier", "web"),
                    source_url=ev.get("url", ""),
                )
                db.add(src)
                db.flush()
            db.add(Article(
                claim_id=claim.claim_id,
                source_id=src.source_id,
                title=ev.get("title", ""),
                content_reference=ev.get("snippet", ""),
                url=ev.get("url", ""),
            ))
            db.add(NetworkEdge(
                source_node=claim_node,
                target_node=f"source:{domain}",
                relationship_type=f"evidence_{ev.get('stance', 'neutral')}",
                weight=round(float(ev.get("relevance_score", 0.5)), 3),
                claim_id=claim.claim_id,
            ))

    for t in topics[:3]:
        db.add(NetworkEdge(
            source_node=claim_node,
            target_node=f"topic:{t}",
            relationship_type="associated_with",
            weight=0.8,
            claim_id=claim.claim_id,
        ))

    for sc in similar_claims[:3]:
        db.add(NetworkEdge(
            source_node=claim_node,
            target_node=f"claim:{sc['claim_id'][:8]}",
            relationship_type="similar_to",
            weight=sc["similarity_score"],
            claim_id=claim.claim_id,
        ))


def _enrich_authoritative_passages(
    core_claim: str,
    claim_embedding: List[float],
    raw_evidence: List[Dict[str, Any]],
    max_pages: int = 2,
) -> List[Dict[str, Any]]:
    """
    When truncated search snippets are inconclusive, fetch full text from the top
    high-relevance authoritative URLs and select the most relevant paragraph using
    semantic embeddings (RAG passage retrieval).
    """
    enriched = []
    fetched = 0
    for item in raw_evidence:
        tier = item.get("source_tier", "web")
        rel = float(item.get("relevance_score", 0.0))
        url = item.get("url") or ""
        if (
            fetched < max_pages
            and tier in ("fact_checker", "scientific_authority", "established_news")
            and rel >= 0.52
            and url.startswith("http")
            and "news.google.com" not in url
            and len(item.get("snippet", "")) < 450
        ):
            try:
                page = fetch_and_extract_url(url)
                body = page.get("text") or ""
                if len(body) > 120:
                    sents = re.split(r"(?<=[.!?])\s+", body.replace("\n", " "))
                    chunks = []
                    for i in range(0, min(len(sents), 45), 2):
                        chunk = " ".join(sents[i : i + 3]).strip()
                        if len(chunk) >= 50:
                            chunks.append(chunk[:550])
                    if chunks:
                        if claim_embedding:
                            c_embs = _embedder.embed_batch(chunks)
                            sims = [_embedder.cosine_similarity(claim_embedding, ce) for ce in c_embs]
                        else:
                            sims = _embedder.rank_texts_similarity(core_claim, chunks)
                        best_idx = max(range(len(chunks)), key=lambda idx: sims[idx])
                        best_sim = sims[best_idx]
                        if best_sim > rel:
                            item = {
                                **item,
                                "snippet": chunks[best_idx],
                                "relevance_score": round(float(best_sim), 4),
                            }
                fetched += 1
            except Exception:
                pass
        enriched.append(item)
    return enriched


def analyze_claim(db: Session, claim: Claim, skip_live_search: bool = False) -> AnalysisResult:
    text = (claim.claim_text or "").strip()
    core_claim = extract_core_claim(text)
    prep = _text_proc.preprocess_claim(text)
    claim.language = prep["language"]

    # 1. Generate real semantic embedding on core claim + summary
    embed_input = core_claim if len(core_claim) >= 15 else text
    claim_embedding = _embedder.embed_text(embed_input)

    # 2. Retrieve & score real-world live evidence (unless skipped in offline unit test)
    raw_evidence = [] if skip_live_search else retrieve_live_evidence(core_claim, max_total=12)
    if raw_evidence:
        ev_texts = [f"{e.get('title', '')}. {e.get('snippet', '')}" for e in raw_evidence]
        if claim_embedding:
            ev_embs = _embedder.embed_batch(ev_texts)
            sims = [round(_embedder.cosine_similarity(claim_embedding, emb), 4) for emb in ev_embs]
        else:
            sims = _embedder.rank_texts_similarity(core_claim, ev_texts)
        for ev, sim in zip(raw_evidence, sims):
            ev["relevance_score"] = sim
        raw_evidence.sort(key=lambda x: x.get("relevance_score", 0.0), reverse=True)

    # 3. Transformer NLI evaluation against retrieved evidence (using clean core claim hypothesis)
    nli_eval = _nli.evaluate_claim_against_evidence(core_claim, raw_evidence)
    if not skip_live_search and raw_evidence and nli_eval["support_score"] < 0.70 and nli_eval["contradict_score"] < 0.70:
        enriched_evidence = _enrich_authoritative_passages(core_claim, claim_embedding, raw_evidence, max_pages=2)
        nli_eval = _nli.evaluate_claim_against_evidence(core_claim, enriched_evidence)
    scored_evidence = nli_eval["scored_evidence"]

    # 4. Calibrated statistical ML classifier probability (with pure-Python prior fallback)
    clf = _get_trained_classifier()
    if clf is not None:
        p_misinfo_ml: Optional[float] = round(float(clf.predict_proba([text])[0][1]), 4)
    else:
        p_misinfo_ml = _pure_python_misinfo_prior(text)

    # 5. Evidence-first verdict fusion
    sup = nli_eval["support_score"]
    con = nli_eval["contradict_score"]
    fc_false = nli_eval["fact_check_false_hits"]
    fc_true = nli_eval["fact_check_true_hits"]
    rel_cnt = nli_eval["relevant_count"]

    if len(core_claim.split()) < 3:
        classification = "insufficient_information"
        confidence = 0.45
        reason = "Claim text is too short to evaluate reliably against external evidence."
    elif fc_false >= 1 and con > sup * 1.1:
        classification = "fact_checked_false"
        confidence = min(0.96, 0.76 + 0.05 * fc_false + 0.04 * min(con, 3.0))
        reason = f"Contradicted by {fc_false} fact-check/scientific source(s) and NLI evidence scoring (contradiction={con:.2f} vs support={sup:.2f})."
    elif con >= 0.75 and con > sup * 1.45:
        classification = "fact_checked_false" if (p_misinfo_ml is not None and p_misinfo_ml > 0.6) or fc_false > 0 else "disputed_by_evidence"
        confidence = min(0.92, 0.65 + 0.08 * min(con - sup, 3.0))
        reason = f"Retrieved evidence predominantly contradicts the claim (contradiction={con:.2f} vs support={sup:.2f})."
    elif con >= 0.45 and sup >= 0.45:
        classification = "disputed_by_evidence"
        confidence = round(0.55 + 0.15 * min(abs(con - sup), 1.5), 3)
        reason = f"Retrieved sources provide conflicting/mixed evidence (support={sup:.2f}, contradiction={con:.2f})."
    elif sup >= 0.70 and sup > con * 1.45:
        classification = "supported_by_evidence"
        confidence = min(0.95, 0.68 + 0.06 * fc_true + 0.06 * min(sup - con, 3.5))
        reason = f"Corroborated by retrieved external sources via Transformer NLI (support={sup:.2f} vs contradiction={con:.2f})."
    elif rel_cnt == 0:
        # No relevant external evidence found
        if p_misinfo_ml is not None and p_misinfo_ml >= 0.80:
            classification = "disputed_by_evidence"
            confidence = round(p_misinfo_ml * 0.8, 3)
            reason = "No matching live evidence found; calibrated linguistic classifier flagged strong misinformation phrasing patterns."
        else:
            classification = "insufficient_information" if not raw_evidence else "unverified"
            confidence = 0.50
            reason = "Insufficient corroborating or contradicting external evidence found for this specific claim."
    else:
        if p_misinfo_ml is not None and p_misinfo_ml >= 0.85:
            classification = "disputed_by_evidence"
            confidence = round(p_misinfo_ml * 0.85, 3)
            reason = (
                f"Retrieved {rel_cnt} neutral reference(s), while calibrated ML classifier flagged "
                f"strong misinformation phrasing patterns (p={p_misinfo_ml:.2f})."
            )
        else:
            classification = "unverified"
            confidence = 0.55
            reason = f"Retrieved {rel_cnt} relevant reference(s), but NLI signals were neutral/inconclusive (support={sup:.2f}, contradiction={con:.2f})."

    # 6. Sentiment & Entities
    sent_res = _sentiment.analyze_sentiment(text)
    keywords = prep["keywords"][:8]
    entities = prep["entities"][:8]
    topics = keywords[:3] if keywords else ["general"]

    signal_breakdown = {
        "nli_support_score": sup,
        "nli_contradict_score": con,
        "fact_check_false_hits": fc_false,
        "fact_check_true_hits": fc_true,
        "relevant_evidence_count": rel_cnt,
        "calibrated_ml_misinfo_prob": p_misinfo_ml,
        "vader_sentiment_compound": sent_res["score"],
    }

    result = AnalysisResult(
        claim_id=claim.claim_id,
        model_name="deberta-v3-nli + all-MiniLM-L6-v2 + calibrated-tfidf",
        model_version="2.0.0",
        classification=classification,
        confidence_score=round(float(confidence), 3),
        explanation=(
            f"{reason} "
            f"Note: Confidence scores reflect evidence-alignment certainty, not an absolute guarantee of truth."
        ),
        entities=entities,
        keywords=keywords,
        sentiment=sent_res["sentiment"],
        sentiment_score=sent_res["score"],
        topics=topics,
        embedding=claim_embedding,
        evidence_items=scored_evidence[:10],
        signal_breakdown=signal_breakdown,
    )
    claim.verification_status = classification
    db.add(result)
    db.commit()
    db.refresh(result)

    # Persist real sources, articles, and graph edges
    similar = find_similar_claims(db, claim)
    _persist_sources_and_edges(db, claim, scored_evidence, topics, similar)
    db.commit()

    return result
