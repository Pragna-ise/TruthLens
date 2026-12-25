"""
TruthLens 2.1 Live News Intelligence & Unified Investigation Endpoints
"""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional
import uuid
from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile
from pydantic import BaseModel, Field

from ....core.security import validate_and_save_upload
from ....services.article_emotion_service import article_emotion_service
from ....services.emotion_service import emotion_service
from ....services.history_service import history_service
from ....services.live_news_service import live_news_service
from ....services.verification_service import verification_service
from .auth import get_optional_current_user

router = APIRouter()


class BatchArticleEmotionRequest(BaseModel):
    article_ids: List[str] = Field(..., min_length=1, max_length=100)


@router.get("/news", summary="List live/cached news intelligence articles with filters, emotion filter, time window, and DB-only verification status")
def list_live_news(
    language: str = Query("all"),
    category: str = Query("all"),
    emotion: str = Query("all"),
    search: Optional[str] = Query(default=None, max_length=200),
    time_window: str = Query("all", pattern="^(all|1h|24h|7d)$"),
    sort_by: str = Query("published_at", pattern="^(published_at|retrieved_at)$"),
    page: int = Query(1, ge=1),
    page_size: int = Query(24, ge=1, le=100),
) -> Dict[str, Any]:
    return live_news_service.list_news(
        language=language,
        category=category,
        emotion=emotion,
        search=search,
        time_window=time_window,
        sort_by=sort_by,
        page=page,
        page_size=page_size,
    )


@router.get("/news/emotion/overview", summary="Real database-backed Live News Emotion Intelligence overview")
def get_live_news_emotion_overview() -> Dict[str, Any]:
    return article_emotion_service.get_live_news_emotion_overview()


@router.post("/news/emotion/batch", summary="Retrieve persisted per-article emotion analyses for a batch of article IDs")
def get_batch_article_emotions(req: BatchArticleEmotionRequest) -> Dict[str, Any]:
    return {"items": article_emotion_service.get_batch_article_emotions(req.article_ids)}


@router.post("/news/emotion/backfill", summary="Trigger bounded emotion backfill for stored articles lacking persisted emotion analysis")
def trigger_article_emotion_backfill(limit: int = Query(100, ge=1, le=500)) -> Dict[str, Any]:
    return article_emotion_service.process_pending_articles(limit=limit, publish_events=True)


@router.post("/news/refresh", summary="Refresh legitimate RSS and configured external news feeds")
def refresh_live_news(max_per_provider: int = Query(6, ge=1, le=15)) -> Dict[str, Any]:
    return live_news_service.refresh_live_feeds(max_per_provider=max_per_provider)


@router.get("/news/status", summary="Inspect live news provider & external search connectivity status")
def live_news_status() -> Dict[str, Any]:
    return live_news_service.get_provider_status()


@router.get("/news/{news_id}", summary="Get details for a retrieved news article including DB-only verification and per-article emotion")
def get_news_detail(news_id: str) -> Dict[str, Any]:
    item = live_news_service.get_news_item(news_id)
    if not item:
        raise HTTPException(status_code=404, detail=f"News item '{news_id}' not found.")
    item["article_emotion"] = article_emotion_service.get_article_emotion(news_id)
    return item


@router.get("/news/{news_id}/emotion", summary="Retrieve full persisted 3-modality Emotion Intelligence for one Live News article")
def get_single_article_emotion(news_id: str) -> Dict[str, Any]:
    res = article_emotion_service.get_article_emotion(news_id)
    if not res:
        raise HTTPException(status_code=404, detail=f"News item '{news_id}' not found.")
    return res


@router.get("/news/{news_id}/emotion/{modality}", summary="Retrieve modality-specific (textual, vocal, facial) Emotion Intelligence for one article")
def get_single_article_emotion_modality(news_id: str, modality: str) -> Dict[str, Any]:
    res = article_emotion_service.get_article_modality(news_id, modality)
    if res is None:
        raise HTTPException(status_code=404, detail=f"Emotion modality '{modality}' for article '{news_id}' not found.")
    return res


@router.post("/news/{news_id}/emotion/analyze", summary="Request or retry idempotent textual Emotion Intelligence for a Live News article")
def trigger_single_article_emotion(news_id: str, force: bool = Query(False)) -> Dict[str, Any]:
    res = article_emotion_service.analyze_article_textual(news_id, force=force, publish_events=True)
    if not res:
        raise HTTPException(status_code=404, detail=f"News item '{news_id}' not found.")
    return article_emotion_service.get_article_emotion(news_id) or res


@router.post("/news/{news_id}/emotion/media", summary="Associate actual audio or video media with a Live News article for separate vocal/facial analysis")
async def analyze_article_associated_media(
    news_id: str,
    file: UploadFile = File(...),
    modality: str = Form("audio"),
    language: str = Form("auto"),
) -> Dict[str, Any]:
    if modality not in ("audio", "video"):
        raise HTTPException(status_code=400, detail="Modality must be 'audio' or 'video'.")
    if not live_news_service.get_news_item(news_id):
        raise HTTPException(status_code=404, detail=f"News item '{news_id}' not found.")
    saved_path, _ = await validate_and_save_upload(file, modality)
    try:
        return article_emotion_service.analyze_article_media(
            article_id=news_id,
            audio_path=saved_path if modality == "audio" else None,
            video_path=saved_path if modality == "video" else None,
            language_hint=language,
        )
    finally:
        try:
            if saved_path.exists():
                saved_path.unlink()
        except Exception:
            pass


@router.get("/news/{news_id}/verification", summary="Retrieve strict database-only claim verification for a stored news article")
def get_article_db_verification(news_id: str) -> Dict[str, Any]:
    item = live_news_service.get_news_item(news_id)
    if not item:
        raise HTTPException(status_code=404, detail=f"News item '{news_id}' not found.")
    if item.get("db_verification"):
        return item["db_verification"]
    proc = live_news_service.process_article(news_id)
    if not proc or not proc.get("db_verification"):
        raise HTTPException(status_code=500, detail="Unable to complete database-only verification.")
    return proc["db_verification"]


@router.post("/news/{news_id}/verify-db", summary="Re-run strict database-only claim verification and delayed community matching")
def rerun_article_db_verification(news_id: str) -> Dict[str, Any]:
    proc = live_news_service.process_article(news_id)
    if not proc:
        raise HTTPException(status_code=404, detail=f"News item '{news_id}' not found.")
    return proc


@router.post("/news/{news_id}/save-investigation", summary="Save a stored article's strict database-only verification to Investigation History")
def save_article_db_verification_to_history(
    news_id: str,
    user: Optional[Dict[str, Any]] = Depends(get_optional_current_user),
) -> Dict[str, Any]:
    item = live_news_service.get_news_item(news_id)
    if not item:
        raise HTTPException(status_code=404, detail=f"News item '{news_id}' not found.")
    verif = item.get("db_verification")
    if not verif:
        proc = live_news_service.process_article(news_id)
        if not proc or not proc.get("db_verification"):
            raise HTTPException(status_code=500, detail="Unable to generate database-only verification.")
        verif = proc["db_verification"]

    # Map DB-only verification into the canonical Investigation History payload cleanly
    verdict_map = {
        "SUPPORTED BY DATABASE REPORTS": "SUPPORTED",
        "CONTRADICTED BY DATABASE REPORTS": "CONTRADICTED",
        "MIXED DATABASE EVIDENCE": "PARTIALLY_SUPPORTED",
        "OUTDATED OR MISSING CONTEXT": "OUTDATED_INFORMATION",
        "OPINION / NOT OBJECTIVELY VERIFIABLE": "OPINION_OR_NON_FACTUAL",
        "INSUFFICIENT DATABASE EVIDENCE": "INSUFFICIENT_EVIDENCE",
    }
    mapped_verdict = verdict_map.get(verif["overall_verdict"], "INSUFFICIENT_EVIDENCE")
    now_iso = datetime.now(timezone.utc).isoformat()
    inv_id = f"INV-DB-{datetime.now(timezone.utc).strftime('%Y%m%d%H%M%S')}-{uuid.uuid4().hex[:6].upper()}"
    inv_payload: Dict[str, Any] = {
        "investigation_id": inv_id,
        "created_at": now_iso,
        "title": f"[DB Verification] {item['title'][:110]}",
        "input_type": "live_news_db_verification",
        "original_input": f"{item['title']}. {item['summary']}",
        "input_text": f"{item['title']}. {item['summary']}",
        "source_url": item.get("source_url"),
        "detected_language": {"code": item.get("language", "en"), "name": item.get("language", "en")},
        "requested_language": item.get("language", "en"),
        "overall_verdict": mapped_verdict,
        "db_only_verdict": verif["overall_verdict"],
        "reasoning_summary": verif["explanation"],
        "verification_mode": "STRICT_DATABASE_ONLY",
        "provenance": {"engine_version": "truthlens-db-only-engine-2.6.0", "ml_models_status": {"external_search_invoked": False}},
        "claims": [
            {
                "claim_index": c["claim_index"],
                "text": c["text"],
                "language": c.get("language", item.get("language", "en")),
                "statement_type": c.get("statement_type", "factual_claim"),
                "is_checkable": c.get("is_checkable", True),
                "verdict": verdict_map.get(c["verdict"], "INSUFFICIENT_EVIDENCE"),
                "db_only_verdict": c["verdict"],
                "reasoning": c.get("reasoning", ""),
                "evaluated_evidence": [
                    {
                        "passage_id": ev["article_id"],
                        "publisher": ev["publisher"],
                        "url": ev.get("source_url"),
                        "title": ev.get("title"),
                        "excerpt": ev.get("relevant_excerpt"),
                        "stance": ev.get("stance"),
                        "discrepancy_classification": ev.get("discrepancy_classification"),
                        "published_at": ev.get("published_at"),
                        "retrieved_at": ev.get("retrieved_at"),
                        "is_independent_source": ev.get("is_independent_source"),
                    }
                    for ev in (
                        (c.get("supporting_reports") or [])
                        + (c.get("contradicting_reports") or [])
                        + (c.get("context_reports") or [])
                    )
                ],
            }
            for c in (verif.get("claims") or [])
        ],
        "limitations": verif.get("limitations") or [verif.get("database_coverage_disclaimer", "")],
        "metadata": {
            "news_id": news_id,
            "publisher": item.get("publisher"),
            "independent_reporting_paths_count": verif.get("independent_reporting_paths_count", 0),
            "discrepancy_summary": verif.get("discrepancy_summary", {}),
            "db_verification": verif,
        },
    }
    saved = history_service.save_investigation(inv_payload, user_id=user["id"] if user else None)
    live_news_service.link_news_investigation(news_id, saved["investigation_id"], verif["overall_verdict"])
    return {
        "saved": True,
        "investigation_id": saved["investigation_id"],
        "news_id": news_id,
        "db_only_verdict": verif["overall_verdict"],
        "overall_verdict": saved["overall_verdict"],
    }


@router.post("/news/{news_id}/investigate", summary="Run unified Claim Verification + Emotion Intelligence on a news item")
def investigate_news_item(
    news_id: str,
    user: Optional[Dict[str, Any]] = Depends(get_optional_current_user),
) -> Dict[str, Any]:
    item = live_news_service.get_news_item(news_id)
    if not item:
        raise HTTPException(status_code=404, detail=f"News item '{news_id}' not found.")

    combined_text = f"{item['title']}. {item['summary']}"
    verification = verification_service.verify_text(
        input_text=combined_text,
        language_hint=item["language"] if item["language"] in ("en", "kn") else "auto",
        source_url=item["source_url"],
        input_type="live_news",
        title=item["title"],
        metadata={"news_id": news_id, "publisher": item["publisher"], "thumbnail_url": item.get("thumbnail_url")},
    )
    saved = history_service.save_investigation(verification, user_id=user["id"] if user else None)
    live_news_service.link_news_investigation(news_id, saved["investigation_id"], saved["overall_verdict"])

    emotion = emotion_service.run_multimodal_emotion_analysis(
        text=combined_text,
        title=f"Emotion Analysis: {item['title'][:80]}",
        user_id=user["id"] if user else None,
    )
    return {
        "news_item": item,
        "investigation": saved,
        "emotion_intelligence": emotion,
        "separation_note": "Claim verification and emotion analysis were computed independently; emotional framing does not determine factual accuracy.",
    }
