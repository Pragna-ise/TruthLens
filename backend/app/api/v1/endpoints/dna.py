"""
TruthLens 2.5 API Endpoints: Information DNA — Story Origin Tracing & Provenance Intelligence
---------------------------------------------------------------------------------------------
Decoupled from retired Narrative Evolution; connects directly to Live News DB (`from-news`).
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field

from ....services.information_dna_service import information_dna_service
from .auth import get_optional_current_user

router = APIRouter(prefix="/dna")


class DnaArticleInput(BaseModel):
    title: str = Field("", max_length=400)
    publisher: str = Field("", max_length=160)
    text: str = Field(..., min_length=5, max_length=20000)
    source_url: Optional[str] = Field(None, max_length=2048)
    published_at: Optional[str] = Field(None, max_length=64)
    updated_at: Optional[str] = Field(None, max_length=64)
    language: str = Field("auto", max_length=16)
    source_type: Optional[str] = Field(None, max_length=64)
    agency_attribution: Optional[str] = Field(None, max_length=64)


class CreateDnaRequest(BaseModel):
    title: str = Field("", max_length=200)
    claim_or_story: str = Field("", max_length=2000)
    urls: List[str] = Field(default_factory=list, max_length=20)
    live_news_ids: List[str] = Field(default_factory=list, max_length=20)
    articles: List[DnaArticleInput] = Field(default_factory=list, max_length=25)


class DnaGuidedInputRequest(BaseModel):
    input_mode: str = Field("description", pattern="^(url|text|description)$")
    url: Optional[str] = Field(None, max_length=2048)
    text: Optional[str] = Field(None, max_length=20000)
    description: Optional[str] = Field(None, max_length=4000)
    publisher: Optional[str] = Field(None, max_length=160)
    published_at: Optional[str] = Field(None, max_length=64)
    manual_fallback_text: Optional[str] = Field(None, max_length=20000)


class AddDnaArticlesRequest(BaseModel):
    urls: List[str] = Field(default_factory=list, max_length=20)
    live_news_ids: List[str] = Field(default_factory=list, max_length=20)
    articles: List[DnaArticleInput] = Field(default_factory=list, max_length=25)


def _load_dna_or_error(inv_id: str, user: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    try:
        data = information_dna_service.get_investigation(inv_id, requester_id=user["id"] if user else None)
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc))
    if not data:
        raise HTTPException(status_code=404, detail=f"Information DNA investigation '{inv_id}' not found.")
    return data


@router.post("", status_code=201, summary="Create an Information DNA story origin & provenance investigation")
@router.post("/", status_code=201, include_in_schema=False)
def create_dna(
    req: CreateDnaRequest,
    user: Optional[Dict[str, Any]] = Depends(get_optional_current_user),
) -> Dict[str, Any]:
    if not (req.urls or req.live_news_ids or req.articles):
        raise HTTPException(status_code=400, detail="Supply at least one article, URL, or live news item ID.")
    return information_dna_service.create_dna_investigation(
        title=req.title,
        claim_or_story=req.claim_or_story,
        urls=req.urls,
        live_news_ids=req.live_news_ids,
        articles=[a.model_dump() for a in req.articles],
        user_id=user["id"] if user else None,
    )


@router.get("", summary="List Information DNA investigations (paginated, owner-scoped)")
@router.get("/", include_in_schema=False)
def list_dna(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    user: Optional[Dict[str, Any]] = Depends(get_optional_current_user),
) -> Dict[str, Any]:
    return information_dna_service.list_investigations(
        requester_id=user["id"] if user else None,
        page=page,
        page_size=page_size,
    )


@router.post("/preview-match", summary="Validate 3-mode Information DNA input and check exact vs related matches in the TruthLens database")
def preview_dna_matches(req: DnaGuidedInputRequest) -> Dict[str, Any]:
    return information_dna_service.preview_story_matches(
        input_mode=req.input_mode,
        url=req.url,
        text=req.text,
        description=req.description,
        publisher=req.publisher,
        published_at=req.published_at,
        manual_fallback_text=req.manual_fallback_text,
    )


@router.post("/trace", summary="Trace a story's Information DNA from Article URL, Article Text, or Story Description")
def trace_dna_guided(
    req: DnaGuidedInputRequest,
    user: Optional[Dict[str, Any]] = Depends(get_optional_current_user),
) -> Dict[str, Any]:
    return information_dna_service.trace_story_from_input(
        input_mode=req.input_mode,
        url=req.url,
        text=req.text,
        description=req.description,
        publisher=req.publisher,
        published_at=req.published_at,
        manual_fallback_text=req.manual_fallback_text,
        user_id=user["id"] if user else None,
    )


@router.post("/from-news/{news_id}", status_code=201, summary="Trace Information DNA directly from a Live News database article")
def trace_from_news(
    news_id: str,
    max_related: int = Query(default=8, ge=1, le=20),
    user: Optional[Dict[str, Any]] = Depends(get_optional_current_user),
) -> Dict[str, Any]:
    res = information_dna_service.trace_from_live_news_article(
        news_id,
        requester_id=user["id"] if user else None,
        max_related=max_related,
    )
    if not res:
        raise HTTPException(status_code=404, detail=f"Live news article '{news_id}' not found.")
    return res


@router.get("/{investigation_id}", summary="Retrieve full Information DNA investigation")
def get_dna(
    investigation_id: str,
    user: Optional[Dict[str, Any]] = Depends(get_optional_current_user),
) -> Dict[str, Any]:
    return _load_dna_or_error(investigation_id, user)


@router.post("/{investigation_id}/articles", summary="Add sources/URLs to an Information DNA investigation")
def add_dna_articles(
    investigation_id: str,
    req: AddDnaArticlesRequest,
    user: Optional[Dict[str, Any]] = Depends(get_optional_current_user),
) -> Dict[str, Any]:
    if not (req.urls or req.live_news_ids or req.articles):
        raise HTTPException(status_code=400, detail="Supply at least one article, URL, or live news item ID.")
    try:
        updated = information_dna_service.add_articles(
            investigation_id,
            urls=req.urls,
            live_news_ids=req.live_news_ids,
            articles=[a.model_dump() for a in req.articles],
            requester_id=user["id"] if user else None,
        )
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc))
    if not updated:
        raise HTTPException(status_code=404, detail=f"Information DNA investigation '{investigation_id}' not found.")
    return updated


@router.get("/{investigation_id}/origin", summary="Retrieve Story Origin Discovery result")
def get_dna_origin(
    investigation_id: str,
    user: Optional[Dict[str, Any]] = Depends(get_optional_current_user),
) -> Dict[str, Any]:
    data = _load_dna_or_error(investigation_id, user)
    return {"investigation_id": investigation_id, "origin_discovery": data["origin_discovery"]}


@router.get("/{investigation_id}/graph", summary="Retrieve interactive Information DNA Provenance Graph")
def get_dna_graph(
    investigation_id: str,
    user: Optional[Dict[str, Any]] = Depends(get_optional_current_user),
) -> Dict[str, Any]:
    data = _load_dna_or_error(investigation_id, user)
    return {"investigation_id": investigation_id, "provenance_graph": data["provenance_graph"]}


@router.get("/{investigation_id}/timeline", summary="Retrieve Propagation Timeline")
def get_dna_timeline(
    investigation_id: str,
    user: Optional[Dict[str, Any]] = Depends(get_optional_current_user),
) -> Dict[str, Any]:
    data = _load_dna_or_error(investigation_id, user)
    return {"investigation_id": investigation_id, "timeline": data["timeline"]}


@router.get("/{investigation_id}/dependencies", summary="Retrieve 8-class source dependencies & cross-lingual propagation")
def get_dna_dependencies(
    investigation_id: str,
    user: Optional[Dict[str, Any]] = Depends(get_optional_current_user),
) -> Dict[str, Any]:
    data = _load_dna_or_error(investigation_id, user)
    return {
        "investigation_id": investigation_id,
        "source_dependencies": data["source_dependencies"],
        "cross_lingual_propagation": data["cross_lingual_propagation"],
        "unresolved_relationships": data["unresolved_relationships"],
    }


@router.get("/{investigation_id}/primary-sources", summary="Retrieve Primary Source references & Evidence Independence analysis")
def get_dna_primary_sources(
    investigation_id: str,
    user: Optional[Dict[str, Any]] = Depends(get_optional_current_user),
) -> Dict[str, Any]:
    data = _load_dna_or_error(investigation_id, user)
    return {
        "investigation_id": investigation_id,
        "primary_sources": data["primary_sources"],
        "independence_analysis": data["independence_analysis"],
    }


@router.get("/{investigation_id}/export", summary="Export Information DNA provenance report (markdown or json)")
def export_dna_report(
    investigation_id: str,
    format: str = Query(default="markdown", pattern="^(markdown|json)$"),
    user: Optional[Dict[str, Any]] = Depends(get_optional_current_user),
) -> Dict[str, Any]:
    try:
        rep = information_dna_service.export_report(
            investigation_id,
            fmt=format,
            requester_id=user["id"] if user else None,
        )
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc))
    if not rep:
        raise HTTPException(status_code=404, detail=f"Information DNA investigation '{investigation_id}' not found.")
    return rep
