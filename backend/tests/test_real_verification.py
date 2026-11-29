import os
import json
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database.session import Base
from app.models.role import Role
from app.models.user import User
from app.models.claim import Claim
from app.core.security import hash_password
from app.services.analysis_service import analyze_claim, find_similar_claims
from app.services.content_extractor import extract_text_from_upload, fetch_and_extract_url
from app.services.analytics_service import get_dashboard_overview, get_topics, get_sources_stats, get_sentiment_stats
from app.services.propagation_service import get_graph_data, get_graph_metrics


def _make_session():
    eng = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(bind=eng)
    Session = sessionmaker(bind=eng)
    db = Session()
    r = Role(role_name="general_user", description="test")
    db.add(r)
    db.commit()
    db.refresh(r)
    u = User(
        full_name="Tester",
        email="tester@example.com",
        password_hash=hash_password("StrongPassword123!"),
        role_id=r.role_id,
        is_verified=True,
        is_active=True,
    )
    db.add(u)
    db.commit()
    db.refresh(u)
    return db, u


def test_document_upload_extraction():
    txt = extract_text_from_upload("notes.txt", b"This is a sample claim document about vaccines.")
    assert "sample claim document" in txt

    csv_text = extract_text_from_upload("claims.csv", b"claim,status\nEarth is round,true\n")
    assert "Earth is round" in csv_text

    with pytest.raises(ValueError):
        extract_text_from_upload("malware.exe", b"MZ...")


def test_url_fetcher_ssrf_blocked():
    with pytest.raises(ValueError):
        fetch_and_extract_url("http://127.0.0.1:8001/health")
    with pytest.raises(ValueError):
        fetch_and_extract_url("http://169.254.169.254/latest/meta-data/")


def test_trained_model_metrics_exist_and_accurate():
    metrics_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../ml-engine/models/model_metrics.json"))
    assert os.path.exists(metrics_path), "Calibrated classifier must be trained before running tests"
    with open(metrics_path, "r") as f:
        metrics = json.load(f)
    assert metrics["accuracy"] >= 0.85
    assert metrics["f1_macro"] >= 0.85


def test_real_live_claim_verification_and_analytics():
    db, user = _make_session()
    try:
        cases = [
            ("Drinking bleach cures COVID-19", {"fact_checked_false", "disputed_by_evidence"}),
            ("5G cellular towers spread coronavirus", {"fact_checked_false", "disputed_by_evidence"}),
            ("Earth revolves around the Sun", {"supported_by_evidence"}),
            ("Antibiotics treat bacterial infections and are ineffective against viruses", {"supported_by_evidence"}),
            ("Water boils at 100 degrees Celsius at standard atmospheric pressure", {"supported_by_evidence"}),
            ("My neighbor Ramesh painted his bicycle green in a quiet alley yesterday", {"unverified", "insufficient_information"}),
        ]
        correct = 0
        for text, expected in cases:
            c = Claim(claim_text=text, submitted_by=user.user_id)
            db.add(c)
            db.commit()
            db.refresh(c)
            res = analyze_claim(db, c, skip_live_search=False)
            if res.classification in expected:
                correct += 1
            print(f"\n[LIVE BENCHMARK] '{text}' -> {res.classification} ({res.confidence_score}) | expected={expected} | ev={len(res.evidence_items or [])} | signals={res.signal_breakdown}")

        # Expect at least 5/6 (83%+) accuracy across real false, true, and unverifiable claims
        assert correct >= 5, f"Live verification accuracy too low: {correct}/6"

        # Verify real DB analytics & knowledge graph
        ov = get_dashboard_overview(db)
        assert ov["total_claims"] == 6
        assert ov["is_simulated"] is False

        topics = get_topics(db)
        assert len(topics["topics"]) > 0

        sources = get_sources_stats(db)
        assert len(sources["sources"]) > 0

        sent = get_sentiment_stats(db)
        assert sum(sent["counts"].values()) == 6

        graph = get_graph_data(db, "all")
        assert len(graph["nodes"]) > 0
        assert len(graph["edges"]) > 0

        metrics = get_graph_metrics(db, "all")
        assert metrics["node_count"] > 0

        # Verify semantic similarity search works across similar claims
        c_sim = Claim(claim_text="Consuming chlorine dioxide bleach treats coronavirus infection", submitted_by=user.user_id)
        db.add(c_sim)
        db.commit()
        db.refresh(c_sim)
        analyze_claim(db, c_sim, skip_live_search=True)
        sim_list = find_similar_claims(db, c_sim)
        assert len(sim_list) >= 1
        assert any("bleach" in s["claim_text"].lower() for s in sim_list)
    finally:
        db.close()
