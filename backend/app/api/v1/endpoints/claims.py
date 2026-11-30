import os
import uuid
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks, UploadFile, File, Form
from sqlalchemy.orm import Session, sessionmaker

from app.database.session import get_db
from app.models.claim import Claim, AnalysisResult
from app.models.user import User
from app.schemas.claim import ClaimSubmit, ClaimResponse
from app.core.auth_deps import get_current_active_user
from app.core.permissions import require_analyst
from app.services.analysis_service import analyze_claim, find_similar_claims
from app.services.audit_service import log_action
from app.services.url_validator import validate_safe_url
from app.services.content_extractor import fetch_and_extract_url, extract_text_from_upload

router = APIRouter()


def _parse_uuid(val: str) -> uuid.UUID:
    try:
        return uuid.UUID(val)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid UUID format")


def _run_analysis_bg(claim_id: uuid.UUID, bind_engine):
    """Run analysis inside a dedicated DB session bound to the active engine."""
    BgSession = sessionmaker(autocommit=False, autoflush=False, bind=bind_engine)
    bg_db = BgSession()
    try:
        claim = bg_db.query(Claim).filter(Claim.claim_id == claim_id).first()
        if claim:
            analyze_claim(bg_db, claim)
    finally:
        bg_db.close()


@router.post("", status_code=201)
async def submit_claim(
    payload: ClaimSubmit,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    if not payload.claim_text and not payload.source_url:
        raise HTTPException(status_code=400, detail="Provide claim text or a source URL")

    safe_url = None
    extracted_title = ""
    claim_body = (payload.claim_text or "").strip()

    if payload.source_url:
        try:
            safe_url = validate_safe_url(payload.source_url)
            extracted = fetch_and_extract_url(safe_url)
            safe_url = extracted["final_url"]
            extracted_title = extracted["title"]
            if not claim_body:
                claim_body = (
                    f"{extracted['title']}. {extracted['text'][:1500]}".strip(". ")
                    if extracted["text"]
                    else extracted["title"] or safe_url
                )
        except ValueError as e:
            raise HTTPException(status_code=400, detail=f"URL error: {e}")
        except Exception as e:
            if not claim_body:
                raise HTTPException(status_code=400, detail=f"Failed to fetch URL content: {e}")

    claim = Claim(
        claim_text=claim_body,
        submitted_by=current_user.user_id,
        source_url=safe_url,
    )
    db.add(claim)
    db.commit()
    db.refresh(claim)
    log_action(db, "claim_submitted", user_id=current_user.user_id, resource_type="claim", resource_id=claim.claim_id)
    if os.getenv("VERCEL"):
        analyze_claim(db, claim)
    else:
        background_tasks.add_task(_run_analysis_bg, claim.claim_id, db.get_bind())
    return {
        "claim_id": str(claim.claim_id),
        "extracted_title": extracted_title,
        "message": "Claim submitted. Live evidence verification & NLI analysis started.",
    }


@router.post("/upload", status_code=201)
async def upload_claim_document(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    claim_text: Optional[str] = Form(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    raw_bytes = await file.read()
    try:
        doc_text = extract_text_from_upload(file.filename or "", raw_bytes)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    combined = f"{claim_text.strip()}\n\n{doc_text}" if claim_text and claim_text.strip() else doc_text
    claim = Claim(
        claim_text=combined[:15000],
        submitted_by=current_user.user_id,
    )
    db.add(claim)
    db.commit()
    db.refresh(claim)
    log_action(db, "claim_document_uploaded", user_id=current_user.user_id, resource_type="claim", resource_id=claim.claim_id)
    if os.getenv("VERCEL"):
        analyze_claim(db, claim)
    else:
        background_tasks.add_task(_run_analysis_bg, claim.claim_id, db.get_bind())
    return {"claim_id": str(claim.claim_id), "message": "Document processed. Live verification started."}


@router.get("", response_model=List[ClaimResponse])
async def list_claims(
    skip: int = 0,
    limit: int = 20,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    claims = db.query(Claim).order_by(Claim.created_at.desc()).offset(skip).limit(limit).all()
    return [
        ClaimResponse(
            claim_id=str(c.claim_id),
            claim_text=c.claim_text,
            source_url=c.source_url,
            language=c.language,
            verification_status=c.verification_status,
            created_at=c.created_at,
        )
        for c in claims
    ]


@router.get("/{claim_id}", response_model=ClaimResponse)
async def get_claim(
    claim_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    cid = _parse_uuid(claim_id)
    claim = db.query(Claim).filter(Claim.claim_id == cid).first()
    if not claim:
        raise HTTPException(status_code=404, detail="Claim not found")
    return ClaimResponse(
        claim_id=str(claim.claim_id),
        claim_text=claim.claim_text,
        source_url=claim.source_url,
        language=claim.language,
        verification_status=claim.verification_status,
        created_at=claim.created_at,
    )


@router.delete("/{claim_id}")
async def delete_claim(
    claim_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_analyst),
):
    cid = _parse_uuid(claim_id)
    claim = db.query(Claim).filter(Claim.claim_id == cid).first()
    if not claim:
        raise HTTPException(status_code=404, detail="Claim not found")
    db.delete(claim)
    db.commit()
    log_action(db, "claim_deleted", user_id=current_user.user_id, resource_type="claim", resource_id=cid)
    return {"message": "Claim deleted"}


@router.post("/{claim_id}/analyze")
async def trigger_analysis(
    claim_id: str,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    cid = _parse_uuid(claim_id)
    claim = db.query(Claim).filter(Claim.claim_id == cid).first()
    if not claim:
        raise HTTPException(status_code=404, detail="Claim not found")
    background_tasks.add_task(_run_analysis_bg, claim.claim_id, db.get_bind())
    return {"message": "Analysis triggered"}


@router.get("/{claim_id}/analysis")
async def get_analysis(
    claim_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    cid = _parse_uuid(claim_id)
    claim = db.query(Claim).filter(Claim.claim_id == cid).first()
    if not claim:
        raise HTTPException(status_code=404, detail="Claim not found")
    results = db.query(AnalysisResult).filter(AnalysisResult.claim_id == cid).order_by(AnalysisResult.analyzed_at.desc()).all()
    if not results:
        raise HTTPException(status_code=404, detail="No analysis results yet")
    r = results[0]
    similar = find_similar_claims(db, claim)
    return {
        "analysis_id": str(r.analysis_id),
        "claim_id": str(r.claim_id),
        "claim_text": claim.claim_text,
        "language": claim.language,
        "model_name": r.model_name,
        "model_version": r.model_version,
        "classification": r.classification,
        "confidence_score": r.confidence_score,
        "explanation": r.explanation,
        "entities": r.entities,
        "keywords": r.keywords,
        "sentiment": r.sentiment,
        "sentiment_score": r.sentiment_score,
        "topics": r.topics,
        "evidence_items": r.evidence_items or [],
        "signal_breakdown": r.signal_breakdown or {},
        "similar_claims": similar,
        "analyzed_at": r.analyzed_at.isoformat(),
    }
