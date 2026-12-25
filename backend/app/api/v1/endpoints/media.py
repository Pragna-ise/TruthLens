"""
TruthLens 2.0 Multimodal Media Verification & Background Jobs Endpoints (Part 7)
--------------------------------------------------------------------------------
- POST /api/v1/media/image
- POST /api/v1/media/audio
- POST /api/v1/media/video  (supports async job queue + optional sync=true)
- GET  /api/v1/jobs
- GET  /api/v1/jobs/{job_id}
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, BackgroundTasks, Depends, File, Form, HTTPException, Query, UploadFile

from ....core.security import validate_and_save_upload
from ....services.audio_analysis_service import audio_analysis_service
from ....services.history_service import history_service
from ....services.image_analysis_service import image_analysis_service
from ....services.video_analysis_service import video_analysis_service
from .auth import get_optional_current_user

logger = logging.getLogger("truthlens.media")
router = APIRouter()


def _safe_unlink(path: Path) -> None:
    try:
        if path.exists():
            path.unlink()
    except Exception:
        pass


@router.post("/media/image", summary="Validate image, run EXIF/OCR inspection, and verify claims")
async def verify_image_endpoint(
    file: UploadFile = File(...),
    caption: Optional[str] = Form(default=None),
    language: str = Form(default="auto"),
    user: Optional[Dict[str, Any]] = Depends(get_optional_current_user),
) -> Dict[str, Any]:
    saved_path, file_meta = await validate_and_save_upload(file, "image")
    try:
        result = image_analysis_service.analyze_image(
            saved_path, file_meta, user_caption=caption, language_hint=language
        )
        inv_id = None
        if result.get("verification"):
            saved_inv = history_service.save_investigation(
                result["verification"], user_id=user["id"] if user else None
            )
            result["verification"] = saved_inv
            inv_id = saved_inv["investigation_id"]
        media_id = history_service.save_uploaded_media(
            modality="image",
            file_meta=file_meta,
            extra_metadata={"visual_metrics": result["visual_metrics"], "ocr_status": result["ocr"]["status"]},
            investigation_id=inv_id,
            user_id=user["id"] if user else None,
        )
        result["media_id"] = media_id
        return result
    finally:
        _safe_unlink(saved_path)


@router.post("/media/audio", summary="Validate audio, extract librosa prosody, run ASR, and verify claims")
async def verify_audio_endpoint(
    file: UploadFile = File(...),
    transcript: Optional[str] = Form(default=None),
    language: str = Form(default="auto"),
    user: Optional[Dict[str, Any]] = Depends(get_optional_current_user),
) -> Dict[str, Any]:
    saved_path, file_meta = await validate_and_save_upload(file, "audio")
    try:
        result = audio_analysis_service.analyze_audio(
            saved_path, file_meta, user_transcript=transcript, language_hint=language
        )
        inv_id = None
        if result.get("verification"):
            saved_inv = history_service.save_investigation(
                result["verification"], user_id=user["id"] if user else None
            )
            result["verification"] = saved_inv
            inv_id = saved_inv["investigation_id"]
        media_id = history_service.save_uploaded_media(
            modality="audio",
            file_meta=file_meta,
            extra_metadata={
                "acoustic_prosody": result["acoustic_prosody"],
                "transcription_status": result["transcription"]["status"],
            },
            investigation_id=inv_id,
            user_id=user["id"] if user else None,
        )
        result["media_id"] = media_id
        return result
    finally:
        _safe_unlink(saved_path)


def _process_video_job(
    job_id: str,
    video_path: Path,
    file_meta: Dict[str, Any],
    transcript: Optional[str],
    on_screen_text: Optional[str],
    language: str,
    user_id: Optional[str],
) -> Dict[str, Any]:
    history_service.update_job(job_id, status="processing")
    try:
        result = video_analysis_service.analyze_video(
            video_path=video_path,
            file_meta=file_meta,
            user_transcript=transcript,
            user_on_screen_text=on_screen_text,
            language_hint=language,
        )
        inv_id = None
        if result.get("verification"):
            saved_inv = history_service.save_investigation(result["verification"], user_id=user_id)
            result["verification"] = saved_inv
            inv_id = saved_inv["investigation_id"]
        history_service.update_job(job_id, status="completed", result=result, investigation_id=inv_id)
        return result
    except Exception as exc:
        logger.exception("Video processing job %s failed", job_id)
        history_service.update_job(job_id, status="failed", error_message=f"Video processing failed ({type(exc).__name__}).")
        return {"status": "failed", "error": type(exc).__name__}
    finally:
        _safe_unlink(video_path)


@router.post("/media/video", summary="Submit video for keyframe/OCR/audio verification (job-based)")
async def verify_video_endpoint(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    transcript: Optional[str] = Form(default=None),
    on_screen_text: Optional[str] = Form(default=None),
    language: str = Form(default="auto"),
    sync: bool = Query(default=False, description="Process synchronously and return full result immediately"),
    user: Optional[Dict[str, Any]] = Depends(get_optional_current_user),
) -> Dict[str, Any]:
    saved_path, file_meta = await validate_and_save_upload(file, "video")
    user_id = user["id"] if user else None
    media_id = history_service.save_uploaded_media(
        modality="video",
        file_meta=file_meta,
        extra_metadata={"queued": not sync},
        user_id=user_id,
    )
    job = history_service.create_job(job_type="video_verification", media_id=media_id, user_id=user_id)
    job_id = job["job_id"]

    if sync:
        res = _process_video_job(job_id, saved_path, file_meta, transcript, on_screen_text, language, user_id)
        return {"job_id": job_id, "media_id": media_id, "status": "completed", "result": res}

    background_tasks.add_task(
        _process_video_job, job_id, saved_path, file_meta, transcript, on_screen_text, language, user_id
    )
    return {
        "job_id": job_id,
        "media_id": media_id,
        "status": "queued",
        "poll_url": f"/api/v1/jobs/{job_id}",
    }


@router.get("/jobs", summary="List recent multimodal processing jobs (private jobs isolated to owner)")
def list_jobs_endpoint(
    limit: int = Query(default=20, ge=1, le=100),
    user: Optional[Dict[str, Any]] = Depends(get_optional_current_user),
) -> List[Dict[str, Any]]:
    return history_service.list_jobs(
        limit=limit,
        viewer_id=user["id"] if user else None,
        viewer_role=user.get("role", "user") if user else "anonymous",
    )


@router.get("/jobs/{job_id}", summary="Check status and output of a processing job (owner-enforced)")
def get_job_endpoint(
    job_id: str,
    user: Optional[Dict[str, Any]] = Depends(get_optional_current_user),
) -> Dict[str, Any]:
    try:
        job = history_service.get_job(
            job_id,
            viewer_id=user["id"] if user else None,
            viewer_role=user.get("role", "user") if user else "anonymous",
        )
    except PermissionError:
        raise HTTPException(status_code=403, detail="You do not have permission to view this private job.")
    if not job:
        raise HTTPException(status_code=404, detail=f"Job '{job_id}' not found.")
    return job


@router.post("/jobs/{job_id}/cancel", summary="Safely cancel a queued or active processing job (owner-enforced)")
def cancel_job_endpoint(
    job_id: str,
    user: Optional[Dict[str, Any]] = Depends(get_optional_current_user),
) -> Dict[str, Any]:
    outcome = history_service.cancel_job(
        job_id,
        viewer_id=user["id"] if user else None,
        viewer_role=user.get("role", "user") if user else "anonymous",
    )
    if outcome == "not_found":
        raise HTTPException(status_code=404, detail=f"Job '{job_id}' not found.")
    if outcome == "forbidden":
        raise HTTPException(status_code=403, detail="You do not have permission to cancel this private job.")
    return {"job_id": job_id, "status": outcome}
