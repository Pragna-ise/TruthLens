"""
TruthLens 2.1 Multimodal Emotion Intelligence Endpoints (Phase 4)
"""

from __future__ import annotations

import tempfile
from pathlib import Path
from typing import Any, Dict, List, Optional
from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile
from pydantic import BaseModel, Field

from ....core.security import validate_and_save_upload
from ....services.audio_analysis_service import audio_analysis_service
from ....services.emotion_service import emotion_service, get_emotion_taxonomy
from ....services.video_analysis_service import video_analysis_service
from .auth import get_optional_current_user

router = APIRouter()


class TextEmotionRequest(BaseModel):
    text: str = Field(..., min_length=3, max_length=6000)
    title: str = Field("Text Emotion Analysis", max_length=160)


def _safe_unlink(path: Path) -> None:
    try:
        if path.exists():
            path.unlink()
    except Exception:
        pass


@router.get("/emotion/taxonomy", summary="Retrieve TruthLens 2.8 22-category multi-label emotion taxonomy and modality safeguards")
def emotion_taxonomy() -> Dict[str, Any]:
    return get_emotion_taxonomy()


@router.get("/emotion/history", summary="List persisted emotion intelligence analyses (private rows isolated)")
def list_emotion_history(
    limit: int = Query(20, ge=1, le=100),
    user: Optional[Dict[str, Any]] = Depends(get_optional_current_user),
) -> List[Dict[str, Any]]:
    return emotion_service.list_history(
        limit=limit,
        viewer_id=user["id"] if user else None,
        viewer_role=user.get("role", "user") if user else "anonymous",
    )


@router.post("/emotion/text", summary="Analyze English or Kannada text emotion with highlighted cues")
def analyze_text_emotion(
    req: TextEmotionRequest,
    user: Optional[Dict[str, Any]] = Depends(get_optional_current_user),
) -> Dict[str, Any]:
    return emotion_service.run_multimodal_emotion_analysis(
        text=req.text,
        title=req.title,
        user_id=user["id"] if user else None,
    )


@router.post("/emotion/audio", summary="Analyze uploaded audio prosody timeline, waveform, and optional transcript emotion")
async def analyze_audio_emotion(
    file: UploadFile = File(...),
    transcript: Optional[str] = Form(default=None),
    language: str = Form(default="auto"),
    user: Optional[Dict[str, Any]] = Depends(get_optional_current_user),
) -> Dict[str, Any]:
    saved_path, file_meta = await validate_and_save_upload(file, "audio")
    try:
        # Attempt Whisper ASR if available to enrich textual emotion
        asr = audio_analysis_service._transcribe(saved_path, language_hint=language)
        effective_text = asr.get("full_text") or (transcript or "").strip() or None
        res = emotion_service.run_multimodal_emotion_analysis(
            text=effective_text,
            audio_path=saved_path,
            title=f"Audio Emotion: {file_meta['original_filename']}",
            user_id=user["id"] if user else None,
            transcript_segments=asr.get("segments") or [],
        )
        res["file_metadata"] = file_meta
        res["transcription"] = asr
        return res
    finally:
        _safe_unlink(saved_path)


@router.post("/emotion/video", summary="Analyze video audio track (via FFmpeg), transcript, and facial landmark estimates")
async def analyze_video_emotion(
    file: UploadFile = File(...),
    transcript: Optional[str] = Form(default=None),
    language: str = Form(default="auto"),
    user: Optional[Dict[str, Any]] = Depends(get_optional_current_user),
) -> Dict[str, Any]:
    saved_path, file_meta = await validate_and_save_upload(file, "video")
    try:
        with tempfile.TemporaryDirectory(prefix="tl_emo_vid_") as tmpdir:
            wav_path = Path(tmpdir) / "audio.wav"
            ext = video_analysis_service._extract_audio_ffmpeg(saved_path, wav_path)
            audio_file = wav_path if ext["status"] == "ok" else None
            asr = audio_analysis_service._transcribe(audio_file, language_hint=language) if audio_file else {"status": "skipped", "full_text": "", "segments": []}
            effective_text = asr.get("full_text") or (transcript or "").strip() or None
            res = emotion_service.run_multimodal_emotion_analysis(
                text=effective_text,
                audio_path=audio_file,
                video_path=saved_path,
                title=f"Video Emotion: {file_meta['original_filename']}",
                user_id=user["id"] if user else None,
                transcript_segments=asr.get("segments") or [],
            )
            res["file_metadata"] = file_meta
            res["audio_extraction"] = ext
            res["transcription"] = asr
            return res
    finally:
        _safe_unlink(saved_path)
