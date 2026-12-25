"""
TruthLens 2.2 Unified "Start Investigation" API Endpoints (Part B)
------------------------------------------------------------------
Primary entry point supporting all 6 input types:
  - Plain text & claims
  - News article URLs (SSRF-hardened per-hop validation)
  - Existing live RSS news items
  - Images (OCR + forensic screening + contextual claim verification)
  - Audio (Whisper ASR + synchronized vocal/text emotion + verification)
  - Video (Keyframe OCR + FFmpeg audio + Whisper + temporal forensics + emotion + verification)
"""

from __future__ import annotations

from typing import Any, Dict, Literal, Optional
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from pydantic import BaseModel, Field

from ....core.security import validate_and_save_upload
from ....services.unified_investigation_service import unified_investigation_service
from .auth import get_optional_current_user

router = APIRouter()


class UnifiedTextInvestigationRequest(BaseModel):
    input_type: Literal["text", "url", "news_item"] = Field(default="text")
    text: Optional[str] = Field(default=None, max_length=12000)
    url: Optional[str] = Field(default=None, max_length=2048)
    news_item_id: Optional[str] = Field(default=None, max_length=64)
    language: str = Field(default="auto", pattern="^(auto|en|kn)$")
    include_emotion: bool = Field(default=True)
    title: Optional[str] = Field(default=None, max_length=200)


@router.get("/investigate/capabilities", summary="Get unified Start Investigation input routing matrix and engine status")
def get_unified_capabilities() -> Dict[str, Any]:
    return unified_investigation_service.get_capabilities()


@router.post("/investigate/unified", summary="Start a unified investigation from text, article URL, or live news item")
def run_unified_text_investigation(
    req: UnifiedTextInvestigationRequest,
    user: Optional[Dict[str, Any]] = Depends(get_optional_current_user),
) -> Dict[str, Any]:
    try:
        return unified_investigation_service.run_text_or_url_or_news(
            input_type=req.input_type,
            text=req.text,
            url=req.url,
            news_item_id=req.news_item_id,
            language=req.language,
            include_emotion=req.include_emotion,
            title=req.title,
            user_id=user["id"] if user else None,
        )
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.post("/investigate/unified/media", summary="Start a unified investigation from uploaded image, audio, or video")
async def run_unified_media_investigation(
    modality: str = Form(..., pattern="^(image|audio|video)$"),
    file: UploadFile = File(...),
    language: str = Form(default="auto"),
    caption_or_transcript: Optional[str] = Form(default=None),
    include_forensics: bool = Form(default=True),
    include_emotion: bool = Form(default=True),
    user: Optional[Dict[str, Any]] = Depends(get_optional_current_user),
) -> Dict[str, Any]:
    if language not in ("auto", "en", "kn"):
        language = "auto"
    saved_path, file_meta = await validate_and_save_upload(file, modality=modality)
    try:
        return unified_investigation_service.run_media_investigation(
            modality=modality,
            file_path=saved_path,
            file_meta=file_meta,
            language=language,
            caption_or_transcript=caption_or_transcript,
            include_forensics=include_forensics,
            include_emotion=include_emotion,
            user_id=user["id"] if user else None,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    finally:
        # Privacy hygiene: remove temporary uploaded file immediately after synchronous extraction
        try:
            saved_path.unlink(missing_ok=True)
        except Exception:
            pass
