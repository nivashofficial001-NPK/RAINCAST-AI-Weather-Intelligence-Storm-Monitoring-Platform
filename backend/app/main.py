"""RAINCAST FastAPI application entry point."""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.v1.routes import router as v1_router
from app.core.config import get_settings
from app.core.logging import configure_logging
from app.core.security import RateLimitMiddleware, SecurityHeadersMiddleware
from app.database.seed import seed_database
from app.database.session import SessionLocal, init_db
from app.ml.inference import sync_registered_models
from app.schedulers.jobs import start_scheduler, stop_scheduler

settings = get_settings()
configure_logging(settings.log_level)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    logger.info("Starting %s v%s (%s)", settings.app_name, settings.app_version, settings.app_env)
    init_db()
    db = SessionLocal()
    try:
        seed_database(db)
        synced = sync_registered_models(db)
        logger.info("Seed complete. Registered %d ML model(s).", synced)
    finally:
        db.close()

    start_scheduler()
    yield
    stop_scheduler()
    logger.info("RAINCAST shutdown complete.")


app = FastAPI(
    title="RAINCAST API",
    version=settings.app_version,
    description=(
        "AI Weather Intelligence & Storm Monitoring Platform focused on India. "
        "Strictly separates OBSERVATION, FORECAST, AI_PREDICTION, and OFFICIAL_WARNING data types."
    ),
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

# Middlewares
app.add_middleware(SecurityHeadersMiddleware)
app.add_middleware(
    RateLimitMiddleware,
    requests_per_minute=settings.rate_limit_per_minute,
    trust_proxy_headers=settings.trust_proxy_headers,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "OPTIONS"],
    allow_headers=["Content-Type", "Authorization"],
)


@app.exception_handler(Exception)
async def safe_exception_handler(_request: Request, exc: Exception):
    logger.exception("Unhandled backend exception: %s", type(exc).__name__)
    return JSONResponse(
        status_code=500,
        content={
            "error": "internal_server_error",
            "message": "An unexpected server error occurred. Check backend logs for details.",
        },
    )


app.include_router(v1_router, prefix="/api/v1")


@app.get("/", tags=["Root"])
def root():
    return {
        "name": settings.app_name,
        "version": settings.app_version,
        "docs": "/docs",
        "api_base": "/api/v1",
        "disclaimer": (
            "Informational weather monitoring platform — not an emergency warning authority. "
            "Always follow official IMD/NDMA/SDMA advisories."
        ),
    }
