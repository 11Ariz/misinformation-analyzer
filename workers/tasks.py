import logging
from workers.celery_app import celery_app

logger = logging.getLogger(__name__)


@celery_app.task(bind=True, max_retries=3, default_retry_delay=60)
def analyze_claim_task(self, claim_id: str):
    try:
        from app.database.session import SessionLocal
        from app.models.claim import Claim
        from app.services.analysis_service import analyze_claim

        db = SessionLocal()
        try:
            claim = db.query(Claim).filter(Claim.claim_id == claim_id).first()
            if claim:
                analyze_claim(db, claim)
                logger.info(f"Analysis complete for claim {claim_id}")
        finally:
            db.close()
    except Exception as exc:
        logger.error(f"Analysis failed for claim {claim_id}: {exc}")
        raise self.retry(exc=exc)
