"""
TruthLens 2.7 Unified Evidence Explorer Endpoints (Section D & Unified 3-Stream Workflow)
"""

from __future__ import annotations

from typing import Any, Dict, Optional
from fastapi import APIRouter, HTTPException, Query

from ....services.evidence_explorer_service import evidence_explorer_service

router = APIRouter(prefix="/evidence")


@router.get("/explorer", summary="Search and inspect unified evidence records across Published News, Community Leads, Provenance & Reference Archive")
def query_evidence_explorer(
    q: Optional[str] = Query(default=None, max_length=200),
    stream: str = Query(default="all", pattern="^(all|published_news|community_leads|provenance|reference_archive)$"),
    classification: str = Query(default="all", pattern="^(all|supporting|contradicting|mixed|contextual)$"),
    language: str = Query(default="all", pattern="^(all|en|kn|mixed)$"),
    publisher: Optional[str] = Query(default=None, max_length=120),
    date_from: Optional[str] = Query(default=None, max_length=32),
    date_to: Optional[str] = Query(default=None, max_length=32),
    investigation_id: Optional[str] = Query(default=None, max_length=64),
    article_id: Optional[str] = Query(default=None, max_length=64),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=24, ge=1, le=100),
) -> Dict[str, Any]:
    return evidence_explorer_service.query_evidence(
        q=q,
        stream=stream,
        classification=classification,
        language=language,
        publisher=publisher,
        date_from=date_from,
        date_to=date_to,
        investigation_id=investigation_id,
        article_id=article_id,
        page=page,
        page_size=page_size,
    )


@router.get("/explorer/{evidence_id}", summary="Inspect a single evidence record with matching rationale and provenance links")
def get_evidence_record_detail(evidence_id: str) -> Dict[str, Any]:
    rec = evidence_explorer_service.get_evidence_detail(evidence_id)
    if not rec:
        raise HTTPException(status_code=404, detail=f"Evidence record '{evidence_id}' not found.")
    return rec


@router.get("/article-context/{article_id}", summary="Unified 3-stream context (Live News + Evidence + Information DNA + Community Leads) for an article")
def get_article_unified_context(article_id: str) -> Dict[str, Any]:
    ctx = evidence_explorer_service.get_article_unified_context(article_id)
    if not ctx:
        raise HTTPException(status_code=404, detail=f"Article '{article_id}' not found.")
    return ctx
