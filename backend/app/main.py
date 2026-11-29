import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded

from app.core.config import settings
from app.api.v1.router import api_router
from app.middleware.rate_limit import limiter
from app.database.session import Base, engine
# Ensure all models are imported before create_all
from app.models import role, user, token, claim, source, article, propagation, investigation, audit, report  # noqa: F401

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


from sqlalchemy import text

@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    # Safely add new analysis columns to existing dev SQLite DB if upgrading
    try:
        with engine.begin() as conn:
            for col in ("embedding", "evidence_items", "signal_breakdown"):
                try:
                    conn.execute(text(f"ALTER TABLE analysis_results ADD COLUMN {col} JSON"))
                except Exception:
                    pass
    except Exception:
        pass
    # Pre-warm embedding and NLI models so first user request is fast
    try:
        from app.services.analysis_service import _embedder, _nli
        _embedder.get_model()
        _nli._load_nli()
    except Exception as e:
        logger.warning(f"Model warmup skipped: {e}")
    yield


app = FastAPI(
    title="Misinformation Propagation & Digital Influence Analyzer",
    description="AI-powered platform for detecting and tracking misinformation spread",
    version="1.0.0",
    docs_url="/api/docs",
    redoc_url="/api/redoc",
    openapi_url="/api/openapi.json",
    lifespan=lifespan,
)

app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

allowed_origins = list(dict.fromkeys([
    settings.FRONTEND_ORIGIN,
    "http://localhost:5173",
    "http://127.0.0.1:5173",
]))

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "X-CSRF-Token"],
)

app.include_router(api_router, prefix="/api/v1")


@app.get("/health")
async def health():
    return {"status": "ok", "app": settings.APP_NAME}


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.error(f"Unhandled exception: {exc}", exc_info=True)
    return JSONResponse(status_code=500, content={"detail": "Internal server error"})
