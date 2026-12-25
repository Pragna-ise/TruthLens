"""
TruthLens 2.5 Source Management & Ingestion Control Endpoints (Part 2.2)
"""

from __future__ import annotations

from typing import Any, Dict, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field

from ....services.live_ingestion_scheduler import live_ingestion_scheduler
from ....services.live_news_service import (
    MAX_POLL_INTERVAL_SECONDS,
    MIN_POLL_INTERVAL_SECONDS,
    live_news_service,
)
from ....services.source_diversity_service import source_diversity_service
from .auth import get_optional_current_user, require_current_user

router = APIRouter(prefix="/sources")


class AddSourceRequest(BaseModel):
    name: str = Field(..., min_length=2, max_length=180)
    url: str = Field(..., min_length=10, max_length=2048)
    language: str = Field("en", pattern="^(en|kn|mixed)$")
    category: str = Field("General", min_length=2, max_length=64)
    source_category: str = Field("wire_and_journalism", max_length=64)
    jurisdiction: str = Field("India", max_length=128)
    poll_interval_seconds: int = Field(300, ge=MIN_POLL_INTERVAL_SECONDS, le=MAX_POLL_INTERVAL_SECONDS)


class UpdateSourceRequest(BaseModel):
    is_active: Optional[bool] = None
    poll_interval_seconds: Optional[int] = Field(None, ge=MIN_POLL_INTERVAL_SECONDS, le=MAX_POLL_INTERVAL_SECONDS)


@router.get("", summary="List all managed news sources with health states and ingestion stats")
@router.get("/", include_in_schema=False)
def list_sources(include_history: bool = Query(default=False)) -> Dict[str, Any]:
    res = live_news_service.list_sources(include_history=include_history)
    res["scheduler"] = live_ingestion_scheduler.get_status()
    return res


@router.get("/diversity", summary="Evaluate publisher concentration, unique parent organizations, syndication %, language balance & feed uptime")
def get_source_diversity(max_articles: int = Query(default=500, ge=20, le=2000)) -> Dict[str, Any]:
    return source_diversity_service.evaluate_diversity(max_articles=max_articles)


@router.get("/{source_id}", summary="Inspect single news source and its health history")
def get_source(source_id: str) -> Dict[str, Any]:
    src = live_news_service.get_source(source_id)
    if not src:
        raise HTTPException(status_code=404, detail=f"News source '{source_id}' not found.")
    return src


@router.post("", status_code=201, summary="Add a verified RSS/Atom news source (SSRF-validated; requires authentication)")
@router.post("/", status_code=201, include_in_schema=False)
def add_source(
    req: AddSourceRequest,
    user: Dict[str, Any] = Depends(require_current_user),
) -> Dict[str, Any]:
    try:
        return live_news_service.add_source(
            name=req.name,
            url=req.url,
            language=req.language,
            category=req.category,
            source_category=req.source_category,
            jurisdiction=req.jurisdiction,
            poll_interval_seconds=req.poll_interval_seconds,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.patch("/{source_id}", summary="Enable/disable a source or update safe polling interval (requires authentication)")
def update_source(
    source_id: str,
    req: UpdateSourceRequest,
    user: Dict[str, Any] = Depends(require_current_user),
) -> Dict[str, Any]:
    try:
        updated = live_news_service.update_source(
            source_id,
            is_active=req.is_active,
            poll_interval_seconds=req.poll_interval_seconds,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    if not updated:
        raise HTTPException(status_code=404, detail=f"News source '{source_id}' not found.")
    return updated


@router.post("/{source_id}/test", summary="Test a single managed news source immediately")
def test_source(
    source_id: str,
    user: Optional[Dict[str, Any]] = Depends(get_optional_current_user),
) -> Dict[str, Any]:
    src = live_news_service.get_source(source_id)
    if not src:
        raise HTTPException(status_code=404, detail=f"News source '{source_id}' not found.")
    return live_news_service.poll_single_source(src, max_items=4, run_processing=True)


@router.post("/poll-now", summary="Trigger an immediate ingestion and recovery cycle")
def poll_now(
    only_due: bool = Query(default=False),
    user: Optional[Dict[str, Any]] = Depends(get_optional_current_user),
) -> Dict[str, Any]:
    return live_ingestion_scheduler.run_cycle(only_due=only_due, max_per_provider=6)
