from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.database.session import get_db
from app.core.auth_deps import get_current_active_user
from app.models.user import User
from app.services.analytics_service import (
    get_dashboard_overview,
    get_topics,
    get_anomalies,
    get_sources_stats,
    get_sentiment_stats,
)

router = APIRouter()


@router.get("/overview")
async def overview(db: Session = Depends(get_db), current_user: User = Depends(get_current_active_user)):
    return get_dashboard_overview(db)


@router.get("/topics")
async def topics(db: Session = Depends(get_db), current_user: User = Depends(get_current_active_user)):
    return get_topics(db)


@router.get("/sources")
async def sources(db: Session = Depends(get_db), current_user: User = Depends(get_current_active_user)):
    return get_sources_stats(db)


@router.get("/sentiment")
async def sentiment(db: Session = Depends(get_db), current_user: User = Depends(get_current_active_user)):
    return get_sentiment_stats(db)


@router.get("/anomalies")
async def anomalies(db: Session = Depends(get_db), current_user: User = Depends(get_current_active_user)):
    return get_anomalies(db)
