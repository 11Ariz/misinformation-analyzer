from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.database.session import get_db
from app.core.auth_deps import get_current_active_user
from app.models.user import User
from app.services.propagation_service import get_propagation_data, get_graph_data, get_graph_metrics

router = APIRouter()


@router.get("/{claim_id}")
async def propagation_data(claim_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_active_user)):
    return get_propagation_data(db, claim_id)


@router.get("/{claim_id}/graph")
async def graph_data(claim_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_active_user)):
    return get_graph_data(db, claim_id)


@router.get("/{claim_id}/metrics")
async def graph_metrics(claim_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_active_user)):
    return get_graph_metrics(db, claim_id)


@router.get("/{claim_id}/timeline")
async def propagation_timeline(claim_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_active_user)):
    data = get_propagation_data(db, claim_id)
    return {"claim_id": claim_id, "timeline": data.get("events", []), "is_simulated": data.get("is_simulated", False)}
