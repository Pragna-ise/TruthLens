"""
TruthLens 2.1 Deepfake & Visual Forensics Endpoints (Phase 3)
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List, Optional
from fastapi import APIRouter, BackgroundTasks, Depends, File, Query, UploadFile

from ....core.security import validate_and_save_upload
from ....services.deepfake_service import deepfake_service
from ....services.history_service import history_service
from .auth import get_optional_current_user

router = APIRouter()


def _safe_unlink(path: Path) -> None:
    try:
        if path.exists():
            path.unlink()
    except Exception:
        pass


@router.get("/deepfake/capabilities", summary="Honest deepfake & visual forensics model capabilities")
def get_deepfake_capabilities() -> Dict[str, Any]:
    return deepfake_service.get_capabilities()


@router.get("/deepfake/history", summary="List persisted deepfake & forensic analyses (private rows isolated)")
def get_deepfake_history(
    limit: int = Query(20, ge=1, le=100),
    user: Optional[Dict[str, Any]] = Depends(get_optional_current_user),
) -> List[Dict[str, Any]]:
    return deepfake_service.list_history(
        limit=limit,
        viewer_id=user["id"] if user else None,
        viewer_role=user.get("role", "user") if user else "anonymous",
    )


@router.post("/deepfake/image", summary="Analyze an uploaded image using YuNet face detection, ELA, noise, and EXIF forensics")
async def analyze_deepfake_image(
    file: UploadFile = File(...),
    user: Optional[Dict[str, Any]] = Depends(get_optional_current_user),
) -> Dict[str, Any]:
    saved_path, file_meta = await validate_and_save_upload(file, "image")
    try:
        return deepfake_service.analyze_image(saved_path, file_meta, user_id=user["id"] if user else None)
    finally:
        _safe_unlink(saved_path)


def _run_deepfake_video_job(job_id: str, video_path: Path, file_meta: Dict[str, Any], user_id: Optional[str]) -> Dict[str, Any]:
    history_service.update_job(job_id, status="processing")
    try:
        res = deepfake_service.analyze_video(video_path, file_meta, user_id=user_id)
        history_service.update_job(job_id, status="completed", result=res)
        return res
    except Exception as exc:
        history_service.update_job(job_id, status="failed", error_message=f"Deepfake video analysis failed ({type(exc).__name__}).")
        return {"status": "failed"}
    finally:
        _safe_unlink(video_path)


@router.post("/deepfake/video", summary="Analyze video frames for temporal facial, illumination, and ELA anomalies")
async def analyze_deepfake_video(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    sync: bool = Query(default=True, description="Run immediately (true) or queue in background (false)"),
    user: Optional[Dict[str, Any]] = Depends(get_optional_current_user),
) -> Dict[str, Any]:
    saved_path, file_meta = await validate_and_save_upload(file, "video")
    user_id = user["id"] if user else None
    media_id = history_service.save_uploaded_media("video", file_meta, {"deepfake_scan": True}, user_id=user_id)
    job = history_service.create_job("deepfake_video", media_id=media_id, user_id=user_id)
    job_id = job["job_id"]

    if sync:
        res = _run_deepfake_video_job(job_id, saved_path, file_meta, user_id)
        return {"job_id": job_id, "status": "completed", "result": res}

    background_tasks.add_task(_run_deepfake_video_job, job_id, saved_path, file_meta, user_id)
    return {"job_id": job_id, "status": "queued", "poll_url": f"/api/v1/jobs/{job_id}"}
