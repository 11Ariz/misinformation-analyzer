import uuid
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.core.auth_deps import get_current_active_user
from app.core.permissions import require_fact_checker
from app.models.user import User
from app.models.claim import Claim
from app.models.investigation import Investigation
from app.schemas.investigation import InvestigationCreate, InvestigationUpdate
from app.services.audit_service import log_action

router = APIRouter()


def _parse_uuid(val: str) -> uuid.UUID:
    try:
        return uuid.UUID(val)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid UUID format")


@router.post("", status_code=201)
async def create_investigation(
    payload: InvestigationCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    cid = _parse_uuid(payload.claim_id)
    claim = db.query(Claim).filter(Claim.claim_id == cid).first()
    if not claim:
        raise HTTPException(status_code=404, detail="Claim not found")
    inv = Investigation(
        claim_id=cid,
        assigned_to=current_user.user_id,
        priority=payload.priority,
        notes=payload.notes,
    )
    db.add(inv)
    db.commit()
    db.refresh(inv)
    log_action(db, "investigation_created", user_id=current_user.user_id, resource_type="investigation", resource_id=inv.investigation_id)
    return {"investigation_id": str(inv.investigation_id), "message": "Investigation created"}


@router.get("")
async def list_investigations(
    skip: int = 0,
    limit: int = 20,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    invs = db.query(Investigation).order_by(Investigation.created_at.desc()).offset(skip).limit(limit).all()
    claim_ids = list({i.claim_id for i in invs if i.claim_id})
    claims_by_id = {}
    if claim_ids:
        claims = db.query(Claim).filter(Claim.claim_id.in_(claim_ids)).all()
        claims_by_id = {c.claim_id: c for c in claims}
    return [
        {
            "investigation_id": str(i.investigation_id),
            "case_code": f"CASE-{str(i.investigation_id)[:6].upper()}",
            "claim_id": str(i.claim_id),
            "claim_text": claims_by_id[i.claim_id].claim_text if i.claim_id in claims_by_id else "Unavailable Claim",
            "verification_status": claims_by_id[i.claim_id].verification_status if i.claim_id in claims_by_id else "unknown",
            "source_platform": claims_by_id[i.claim_id].source_platform if i.claim_id in claims_by_id else None,
            "status": i.status,
            "priority": i.priority,
            "notes": i.notes,
            "created_at": i.created_at.isoformat(),
        }
        for i in invs
    ]


@router.get("/{inv_id}")
async def get_investigation(
    inv_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    iid = _parse_uuid(inv_id)
    inv = db.query(Investigation).filter(Investigation.investigation_id == iid).first()
    if not inv:
        raise HTTPException(status_code=404, detail="Investigation not found")
    claim = db.query(Claim).filter(Claim.claim_id == inv.claim_id).first()
    return {
        "investigation_id": str(inv.investigation_id),
        "case_code": f"CASE-{str(inv.investigation_id)[:6].upper()}",
        "claim_id": str(inv.claim_id),
        "claim_text": claim.claim_text if claim else "Unavailable Claim",
        "verification_status": claim.verification_status if claim else "unknown",
        "status": inv.status,
        "priority": inv.priority,
        "notes": inv.notes,
        "evidence": inv.evidence,
        "created_at": inv.created_at.isoformat(),
    }


@router.patch("/{inv_id}")
async def update_investigation(
    inv_id: str,
    payload: InvestigationUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    iid = _parse_uuid(inv_id)
    inv = db.query(Investigation).filter(Investigation.investigation_id == iid).first()
    if not inv:
        raise HTTPException(status_code=404, detail="Not found")
    if payload.status:
        inv.status = payload.status
    if payload.priority:
        inv.priority = payload.priority
    if payload.notes is not None:
        inv.notes = payload.notes
    db.commit()
    return {"message": "Updated"}


@router.post("/{inv_id}/evidence")
async def attach_evidence(
    inv_id: str,
    evidence: dict,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_fact_checker),
):
    iid = _parse_uuid(inv_id)
    inv = db.query(Investigation).filter(Investigation.investigation_id == iid).first()
    if not inv:
        raise HTTPException(status_code=404, detail="Not found")
    current = list(inv.evidence or [])
    current.append(evidence)
    inv.evidence = current
    db.commit()
    return {"message": "Evidence attached"}


@router.post("/{inv_id}/verify")
async def record_verification(
    inv_id: str,
    decision: dict,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_fact_checker),
):
    iid = _parse_uuid(inv_id)
    inv = db.query(Investigation).filter(Investigation.investigation_id == iid).first()
    if not inv:
        raise HTTPException(status_code=404, detail="Not found")
    new_status = decision.get("verification_status")
    if new_status:
        claim = db.query(Claim).filter(Claim.claim_id == inv.claim_id).first()
        if claim:
            claim.verification_status = new_status
    inv.status = decision.get("investigation_status", "closed")
    db.commit()
    log_action(db, "verification_recorded", user_id=current_user.user_id, resource_type="investigation", resource_id=iid)
    return {"message": "Verification recorded"}
