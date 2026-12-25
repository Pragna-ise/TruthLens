"""
TruthLens 2.8 Unified Multimodal Verification API Endpoints (Part 2)
--------------------------------------------------------------------
Single consolidated API surface supporting all 4 verification input types:
  - POST /api/v1/multimodal/verify/text
  - POST /api/v1/multimodal/verify/image
  - POST /api/v1/multimodal/verify/video  (file upload OR public video URL)
  - POST /api/v1/multimodal/verify/url    (article URL OR public media URL)
  - GET  /api/v1/multimodal/capabilities

Every endpoint executes strictly against stored TruthLens published news
(`live_news_items`) with zero external search, zero Wikipedia fallback,
and automatic temporary-file cleanup.
"""

from __future__ import annotations

import hashlib
import tempfile
from pathlib import Path
from typing import Any, Dict, Optional
from urllib.parse import urlparse

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from pydantic import BaseModel, Field

from ....core.config import settings
from ....core.security import safe_http_get, validate_and_save_upload, validate_external_url
from ....services.multimodal_verification_service import multimodal_verification_service
from .auth import get_optional_current_user

router = APIRouter(prefix="/multimodal")


def _safe_unlink(path: Optional[Path]) -> None:
    if not path:
        return
    try:
        if path.exists():
            path.unlink()
    except Exception:
        pass


class MultimodalTextRequest(BaseModel):
    text: str = Field(..., min_length=5, max_length=8000)
    title: Optional[str] = Field(default=None, max_length=220)
    language: str = Field(default="auto", max_length=16)


class MultimodalUrlRequest(BaseModel):
    url: str = Field(..., min_length=8, max_length=2048)
    language: str = Field(default="auto", max_length=16)
    manual_fallback_text: Optional[str] = Field(default=None, max_length=8000)


@router.get("/capabilities", summary="Inspect unified Multimodal Verification capabilities and limits")
def get_multimodal_capabilities() -> Dict[str, Any]:
    return multimodal_verification_service.get_capabilities()


@router.post("/verify/text", summary="Verify text claims strictly against TruthLens stored news database")
def verify_multimodal_text(
    req: MultimodalTextRequest,
    user: Optional[Dict[str, Any]] = Depends(get_optional_current_user),
) -> Dict[str, Any]:
    return multimodal_verification_service.verify_text(
        text=req.text,
        title=req.title,
        language=req.language,
        user_id=user["id"] if user else None,
    )


@router.post("/verify/image", summary="Verify uploaded image/screenshot via OCR, dHash, signal forensics & DB-only news matching")
async def verify_multimodal_image(
    file: UploadFile = File(...),
    caption: Optional[str] = Form(default=None),
    language: str = Form(default="auto"),
    user: Optional[Dict[str, Any]] = Depends(get_optional_current_user),
) -> Dict[str, Any]:
    saved_path, file_meta = await validate_and_save_upload(file, "image")
    try:
        return multimodal_verification_service.verify_image(
            image_path=saved_path,
            file_meta=file_meta,
            caption=caption,
            language=language,
            user_id=user["id"] if user else None,
        )
    finally:
        _safe_unlink(saved_path)


@router.post("/verify/video", summary="Verify uploaded video clip or public video URL via keyframes, OCR, FFmpeg/Whisper ASR & DB-only matching")
async def verify_multimodal_video(
    file: Optional[UploadFile] = File(default=None),
    video_url: Optional[str] = Form(default=None),
    transcript_hint: Optional[str] = Form(default=None),
    language: str = Form(default="auto"),
    max_frames: int = Form(default=8),
    user: Optional[Dict[str, Any]] = Depends(get_optional_current_user),
) -> Dict[str, Any]:
    if file is not None:
        saved_path, file_meta = await validate_and_save_upload(file, "video")
        try:
            return multimodal_verification_service.verify_video(
                video_path=saved_path,
                file_meta=file_meta,
                transcript_hint=transcript_hint,
                language=language,
                max_frames=max_frames,
                user_id=user["id"] if user else None,
            )
        finally:
            _safe_unlink(saved_path)

    if video_url and video_url.strip():
        cleaned_url = validate_external_url(video_url.strip())
        try:
            resp = safe_http_get(
                cleaned_url,
                timeout=12.0,
                max_redirects=3,
                headers={"User-Agent": "TruthLens-Verifier/2.8 (+https://truthlens.local)"},
            )
        except HTTPException:
            raise
        except Exception as exc:
            raise HTTPException(status_code=400, detail=f"Could not fetch video URL ({type(exc).__name__}).")

        if resp.status_code >= 400:
            raise HTTPException(status_code=400, detail=f"Remote video host returned HTTP {resp.status_code}.")
        ctype = (resp.headers.get("content-type") or "").lower().split(";")[0].strip()
        if not ctype.startswith("video/"):
            raise HTTPException(
                status_code=400,
                detail=f"URL returned '{ctype or 'unknown'}' rather than a direct video stream. Use the URL tab for web articles or upload the video file directly.",
            )
        max_b = min(25 * 1024 * 1024, settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024)
        raw = resp.content
        if not raw or len(raw) > max_b:
            raise HTTPException(status_code=413, detail="Remote video is empty or exceeds maximum allowed size (25 MB).")
        ext = ".mp4" if "mp4" in ctype else ".webm"
        with tempfile.TemporaryDirectory(prefix="tl_vid_url_") as td:
            vp = Path(td) / f"remote_video{ext}"
            vp.write_bytes(raw)
            fmeta = {
                "original_filename": Path(urlparse(str(resp.url)).path).name or f"remote_video{ext}",
                "stored_filename": vp.name,
                "mime_type": ctype,
                "size_bytes": len(raw),
                "sha256": hashlib.sha256(raw).hexdigest(),
            }
            return multimodal_verification_service.verify_video(
                video_path=vp,
                file_meta=fmeta,
                source_url=str(resp.url),
                transcript_hint=transcript_hint,
                language=language,
                max_frames=max_frames,
                user_id=user["id"] if user else None,
            )

    raise HTTPException(status_code=400, detail="Please upload a video file or provide a supported direct public video URL.")


@router.post("/verify/url", summary="Verify article or public media URL with SSRF, redirect, robots.txt & strict DB-only matching")
def verify_multimodal_url(
    req: MultimodalUrlRequest,
    user: Optional[Dict[str, Any]] = Depends(get_optional_current_user),
) -> Dict[str, Any]:
    return multimodal_verification_service.verify_url(
        url=req.url,
        language=req.language,
        manual_fallback_text=req.manual_fallback_text,
        user_id=user["id"] if user else None,
    )
