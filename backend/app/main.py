import os
import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded

from app.core.config import settings
from app.api.v1.router import api_router
from app.middleware.rate_limit import limiter
from app.database.session import Base, engine
from app.models import role, user, token, claim, source, article, propagation, investigation, audit, report  # noqa: F401
from app.services.seed_service import seed_initial_data

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

STATIC_DIR = os.getenv("STATIC_DIR", "/app/static")
_db_initialized = False


def ensure_db_initialized():
    global _db_initialized
    if _db_initialized:
        return
    Base.metadata.create_all(bind=engine)
    try:
        with engine.begin() as conn:
            for col in ("embedding", "evidence_items", "signal_breakdown"):
                try:
                    conn.execute(text(f"ALTER TABLE analysis_results ADD COLUMN {col} JSON"))
                except Exception:
                    pass
    except Exception:
        pass
    try:
        seed_initial_data(analyze_samples=True)
    except Exception as e:
        logger.warning(f"Startup seeding skipped: {e}")
    _db_initialized = True


@asynccontextmanager
async def lifespan(app: FastAPI):
    ensure_db_initialized()
    if not os.getenv("VERCEL"):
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
    o for o in [
        settings.FRONTEND_ORIGIN,
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        f"https://{os.getenv('VERCEL_URL')}" if os.getenv("VERCEL_URL") else None,
        os.getenv("RENDER_EXTERNAL_URL"),
    ] if o
]))

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "X-CSRF-Token"],
)


@app.middleware("http")
async def serverless_db_init_middleware(request: Request, call_next):
    # Ensure schema & seed exist even if serverless adapter skips ASGI lifespan
    if not _db_initialized:
        ensure_db_initialized()
    return await call_next(request)


app.include_router(api_router, prefix="/api/v1")


@app.get("/health")
async def health():
    return {"status": "ok", "app": settings.APP_NAME}


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.error(f"Unhandled exception: {exc}", exc_info=True)
    return JSONResponse(status_code=500, content={"detail": "Internal server error"})


# Serve built React frontend when running in unified container (Docker/Render/HF)
if os.path.isdir(STATIC_DIR) and not os.getenv("VERCEL"):
    assets_dir = os.path.join(STATIC_DIR, "assets")
    if os.path.isdir(assets_dir):
        app.mount("/assets", StaticFiles(directory=assets_dir), name="assets")

    @app.get("/{full_path:path}")
    async def serve_spa(full_path: str):
        if full_path.startswith("api/") or full_path == "health":
            raise HTTPException(status_code=404, detail="Not found")
        candidate = os.path.abspath(os.path.join(STATIC_DIR, full_path))
        static_root = os.path.abspath(STATIC_DIR)
        if candidate.startswith(static_root) and os.path.isfile(candidate):
            return FileResponse(candidate)
        return FileResponse(os.path.join(STATIC_DIR, "index.html"))
