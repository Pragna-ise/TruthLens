"""
TruthLens 2.0 FastAPI Main Application Entrypoint
-------------------------------------------------
- Evidence-first multilingual misinformation verification API.
- Hardened CORS (explicit allowlist, never '*' with credentials).
- Security response headers & sliding-window rate limiting.
- Zero colliding/duplicate route registrations.
- Accurate `/health` reporting database, evidence corpus, and ML model availability.
"""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from typing import Any, Dict

from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from starlette.exceptions import HTTPException as StarletteHTTPException

from .api.v1.router import api_v1_router
from .core.config import settings
from .core.security import MonitoringMiddleware, RateLimitMiddleware, SecurityHeadersMiddleware
from .db.database import db
from .middleware.error_handler import (
    generic_exception_handler,
    http_exception_handler,
    validation_exception_handler,
)
from .routers import (
    analyzer,
    bias,
    channels,
    clusters,
    events,
    factchecks,
    graph,
    inference,
    observatory,
    sample_api,
    timeline,
    validation,
)
from .services.data_service import data_service
from .services.evidence_retrieval_service import evidence_retrieval_service
from .services.inference_service import inference_service
from .services.live_event_bus import live_event_bus
from .services.live_ingestion_scheduler import live_ingestion_scheduler

logging.basicConfig(
    level=logging.DEBUG if settings.DEBUG else logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    live_ingestion_scheduler.start()
    try:
        yield
    finally:
        live_ingestion_scheduler.stop()


app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION,
    lifespan=lifespan,
    description=(
        "TruthLens 2.5 — Continuously Updating Multilingual (English & Kannada) Live News "
        "Intelligence, Strict Database-Only Claim Verification, Information DNA Provenance, "
        "and Anonymous Community Evidence Platform."
    ),
)

# Security, Monitoring & Rate-Limiting Middleware
app.add_middleware(MonitoringMiddleware)
app.add_middleware(SecurityHeadersMiddleware)
app.add_middleware(RateLimitMiddleware, requests_per_minute=settings.RATE_LIMIT_PER_MINUTE)

# Explicit CORS Policy (never wildcard '*' with allow_credentials=True)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "Accept"],
)

# Sanitized Centralized Exception Handlers
app.add_exception_handler(StarletteHTTPException, http_exception_handler)
app.add_exception_handler(RequestValidationError, validation_exception_handler)
app.add_exception_handler(Exception, generic_exception_handler)

# Primary Versioned API v1
app.include_router(api_v1_router)

# Isolated Demo Archive (explicitly under /api/v1/demo — never shadows real endpoints)
app.include_router(sample_api.router)

# Preserved Research Observatory & Local ML Routers (mounted cleanly without collisions)
app.include_router(observatory.router, prefix="/api/observatory")
app.include_router(events.router, prefix="/api/observatory")
app.include_router(channels.router, prefix="/api/observatory")
app.include_router(bias.router, prefix="/api/observatory")
app.include_router(clusters.router, prefix="/api/observatory")
app.include_router(factchecks.router, prefix="/api/observatory")
app.include_router(timeline.router, prefix="/api/observatory")
app.include_router(graph.router, prefix="/api/observatory")
app.include_router(validation.router, prefix="/api/observatory")
app.include_router(inference.router, prefix="/api/v1")
app.include_router(analyzer.router, prefix="/api/v1")


@app.get("/", tags=["Health"])
def root_info() -> Dict[str, Any]:
    return {
        "project": "TruthLens 2.5",
        "version": settings.VERSION,
        "docs": "/docs",
        "health": "/health",
        "metrics": "/api/v1/system/metrics",
        "live_events": "/api/v1/live/events",
        "api_base": "/api/v1",
    }


@app.get("/health", tags=["Health"])
@app.get("/api/v1/health", tags=["Health"])
def health_check() -> Dict[str, Any]:
    db_status = db.health_check()
    ml_status = inference_service.get_health_report()
    manifest = data_service.get_manifest()
    providers = settings.external_provider_status()
    overall = "healthy" if db_status.get("status") == "connected" else "degraded"
    return {
        "status": overall,
        "project": "TruthLens 2.5",
        "version": settings.VERSION,
        "health_dimensions": {
            "service_running": True,
            "database_available": db_status.get("status") == "connected",
            "ml_models_loaded": bool(ml_status["initialized"]),
            "external_search_apis_configured": any(v.get("configured") for v in providers.values()),
            "background_ingestion_enabled": settings.ENABLE_BACKGROUND_INGESTION,
            "note": "HTTP 200 proves API liveness only; inspect individual dependency flags before assuming ML or paid providers are active.",
        },
        "database": db_status,
        "scheduler": live_ingestion_scheduler.get_status(),
        "live_notifications": live_event_bus.get_status(),
        "evidence_corpus_passages": len(evidence_retrieval_service.corpus),
        "ml_models_loaded": ml_status["initialized"],
        "ml_models": {k: v["status"] for k, v in ml_status["models"].items()},
        "external_providers": {k: v["mode"] for k, v in providers.items()},
        "research_clips_indexed": len(manifest),
    }
