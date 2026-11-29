import os
import importlib.util
from collections import Counter, defaultdict
from typing import Dict, Any, List
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.models.claim import Claim, AnalysisResult
from app.models.investigation import Investigation
from app.models.source import Source
from app.models.article import Article
from app.models.propagation import PropagationEvent

ML_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../../ml-engine"))
_spec = importlib.util.spec_from_file_location("ml_detector", os.path.join(ML_ROOT, "anomaly_detection/detector.py"))
_detector = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_detector)


def get_dashboard_overview(db: Session) -> Dict[str, Any]:
    total_claims = db.query(func.count(Claim.claim_id)).scalar() or 0
    false_claims = db.query(func.count(Claim.claim_id)).filter(Claim.verification_status == "fact_checked_false").scalar() or 0
    disputed_claims = db.query(func.count(Claim.claim_id)).filter(Claim.verification_status == "disputed_by_evidence").scalar() or 0
    supported_claims = db.query(func.count(Claim.claim_id)).filter(Claim.verification_status == "supported_by_evidence").scalar() or 0
    unverified = db.query(func.count(Claim.claim_id)).filter(
        Claim.verification_status.in_(["unverified", "insufficient_information"])
    ).scalar() or 0
    active_investigations = db.query(func.count(Investigation.investigation_id)).filter(Investigation.status == "open").scalar() or 0

    # Real claim submission timeline grouped by date (day)
    claims = db.query(Claim.created_at).order_by(Claim.created_at.asc()).all()
    by_day: Dict[str, int] = defaultdict(int)
    for (dt,) in claims:
        if dt:
            by_day[dt.strftime("%Y-%m-%d")] += 1
    claim_trend = [{"date": d, "count": c} for d, c in sorted(by_day.items())]

    anomalies_res = get_anomalies(db)
    return {
        "total_claims": total_claims,
        "false_claims": false_claims,
        "disputed_claims": disputed_claims,
        "supported_claims": supported_claims,
        "unverified_claims": unverified,
        "active_investigations": active_investigations,
        "detected_anomalies": len(anomalies_res.get("anomalies", [])),
        "claim_trend": claim_trend,
        "is_simulated": False,
    }


def get_topics(db: Session) -> Dict[str, Any]:
    results = db.query(AnalysisResult.topics).all()
    counts: Counter = Counter()
    for (topics,) in results:
        if isinstance(topics, list):
            for t in topics:
                if t:
                    counts[str(t).title()] += 1

    if not counts:
        return {"topics": [], "is_simulated": False}

    topics_list = [
        {"topic": topic, "count": cnt, "trend": "rising" if cnt >= 2 else "stable"}
        for topic, cnt in counts.most_common(12)
    ]
    return {"topics": topics_list, "is_simulated": False}


def get_sources_stats(db: Session) -> Dict[str, Any]:
    sources = db.query(Source).all()
    if not sources:
        return {"sources": [], "is_simulated": False}

    items: List[Dict[str, Any]] = []
    for s in sources:
        article_count = db.query(func.count(Article.article_id)).filter(Article.source_id == s.source_id).scalar() or 0
        # Count how many contradicting vs supporting evidence references came from this source
        items.append({
            "source_id": str(s.source_id),
            "name": s.source_name,
            "domain": s.domain,
            "type": s.source_type or "web",
            "url": s.source_url,
            "claim_count": article_count,
            "status": "verified_ref" if s.source_type in ("fact_checker", "scientific_authority") else "observed",
        })
    items.sort(key=lambda x: x["claim_count"], reverse=True)
    return {"sources": items[:50], "is_simulated": False}


def get_sentiment_stats(db: Session) -> Dict[str, Any]:
    rows = db.query(AnalysisResult.sentiment).all()
    counts = Counter(r[0] for r in rows if r[0])
    total = sum(counts.values()) or 1
    return {
        "distribution": {
            "positive": round(100 * counts.get("positive", 0) / total, 1),
            "negative": round(100 * counts.get("negative", 0) / total, 1),
            "neutral": round(100 * counts.get("neutral", 0) / total, 1),
            "mixed": round(100 * counts.get("mixed", 0) / total, 1),
        },
        "counts": dict(counts),
        "is_simulated": False,
    }


def get_anomalies(db: Session) -> Dict[str, Any]:
    # Run real statistical anomaly detection over observed propagation events + claim bursts
    events = db.query(PropagationEvent.observed_at).order_by(PropagationEvent.observed_at.asc()).all()
    by_bucket: Dict[str, int] = defaultdict(int)
    for (dt,) in events:
        if dt:
            by_bucket[dt.strftime("%Y-%m-%d %H:00")] += 1

    if len(by_bucket) < 4:
        # Also include hourly claim volume if propagation events are sparse
        claims = db.query(Claim.created_at).order_by(Claim.created_at.asc()).all()
        for (dt,) in claims:
            if dt:
                by_bucket[dt.strftime("%Y-%m-%d %H:00")] += 1

    buckets = sorted(by_bucket.items())
    if len(buckets) < 3:
        return {"anomalies": [], "is_simulated": False, "note": "More temporal data needed for statistical anomaly detection."}

    counts = [float(c) for _, c in buckets]
    analysis = _detector.analyze_propagation_anomalies(counts)
    anomalies = []
    for a in analysis.get("anomalies", []):
        idx = a["index"]
        ts = buckets[idx][0]
        reasons = a["reasons"]
        anomalies.append({
            "severity": a["severity"],
            "claim_id": None,
            "detected_at": ts,
            "anomaly_score": a["anomaly_score"],
            "description": (
                f"Activity spike ({int(a['value'])} events) at {ts} "
                f"(Z-score: {reasons['z_score']}, MA spike: {reasons['moving_average_spike']})"
            ),
        })
    return {"anomalies": anomalies, "is_simulated": False}
