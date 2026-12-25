"""
TruthLens 2.2 Privacy, Data Retention & Operational Monitoring Endpoints (Part H)
---------------------------------------------------------------------------------
Provides genuine, verifiable privacy & operational controls:
  - GET  /privacy/policy     -> Active retention period, upload scrubbing policy, storage footprint
  - POST /privacy/cleanup    -> Execute retention-based purge of expired records & temp files
  - DELETE /privacy/my-data  -> Authenticated user right-to-erasure across all owned tables
  - GET  /system/metrics     -> Real database counts, table footprint, and storage metrics (zero fake telemetry)
"""

from __future__ import annotations

import shutil
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Optional
from fastapi import APIRouter, Depends, HTTPException, Query

from ....core.config import settings
from ....core.security import operational_metrics
from ....services.history_service import history_service
from ....services.live_news_service import live_news_service
from .auth import get_optional_current_user, require_current_user

router = APIRouter()


def _dir_stats(path) -> Dict[str, Any]:
    if not path.exists():
        return {"files": 0, "bytes": 0}
    files = [p for p in path.rglob("*") if p.is_file()]
    return {"files": len(files), "bytes": sum(p.stat().st_size for p in files)}


@router.get("/privacy/policy", summary="Inspect active privacy, media scrubbing, and data retention policy")
def get_privacy_policy() -> Dict[str, Any]:
    return {
        "retention_days": settings.RETENTION_DAYS,
        "media_upload_policy": {
            "max_upload_size_mb": settings.MAX_UPLOAD_SIZE_MB,
            "randomized_filenames": True,
            "magic_byte_validation": True,
            "synchronous_temp_cleanup": True,
            "stored_hashes_only_in_db": True,
        },
        "user_access_control": {
            "owner_enforced_deletion": True,
            "mine_only_history_filtering": True,
            "user_self_erasure_endpoint": "DELETE /api/v1/privacy/my-data",
        },
        "storage_footprint": {
            "tmp_dir": _dir_stats(settings.TMP_DIR),
            "upload_dir": _dir_stats(settings.UPLOAD_DIR),
        },
        "checked_at": datetime.now(timezone.utc).isoformat(),
    }


@router.post("/privacy/cleanup", summary="Purge expired records and stale temporary media files")
def run_retention_cleanup(
    retention_days: int = Query(default=30, ge=1, le=365),
    user: Optional[Dict[str, Any]] = Depends(get_optional_current_user),
) -> Dict[str, Any]:
    return history_service.purge_expired_data(
        retention_days=retention_days,
        actor_id=user["id"] if user else "system_cleanup",
    )


@router.delete("/privacy/my-data", summary="Erase all persisted investigations, media, emotion & forensic records owned by the signed-in user")
def erase_my_data(user: Dict[str, Any] = Depends(require_current_user)) -> Dict[str, Any]:
    return history_service.purge_user_data(user["id"])


@router.get("/system/metrics", summary="Real operational database, audit, and storage metrics (zero simulated counters)")
def get_operational_metrics() -> Dict[str, Any]:
    db = history_service.db
    table_counts: Dict[str, int] = {}
    with db.connection() as conn:
        for tbl in (
            "users",
            "investigations",
            "claims",
            "evidence_sources",
            "evidence_passages",
            "verdicts",
            "reports",
            "uploaded_media",
            "processing_jobs",
            "human_reviews",
            "audit_logs",
            "live_news_items",
            "deepfake_analyses",
            "emotion_analyses",
        ):
            table_counts[tbl] = int(conn.execute(f"SELECT COUNT(*) AS c FROM {tbl}").fetchone()["c"])

    db_path = Path(db.sqlite_path) if getattr(db, "sqlite_path", None) else None
    db_file_bytes = db_path.stat().st_size if db_path and db_path.exists() else None
    disk = shutil.disk_usage(settings.PROJECT_ROOT)
    bak_dir = settings.PROJECT_ROOT / "backups"
    bak_files = sorted(bak_dir.glob("truthlens_*")) if bak_dir.exists() else []
    return {
        "measured_at": datetime.now(timezone.utc).isoformat(),
        "environment": settings.ENVIRONMENT,
        "version": settings.VERSION,
        "http_telemetry": operational_metrics.snapshot(),
        "database_backend": db.health_check().get("engine", "sqlite"),
        "database_file_bytes": db_file_bytes,
        "table_row_counts": table_counts,
        "rss_provider_health": live_news_service.get_provider_status(),
        "disk_usage_gb": {
            "total": round(disk.total / (1024 ** 3), 2),
            "used": round(disk.used / (1024 ** 3), 2),
            "free": round(disk.free / (1024 ** 3), 2),
        },
        "backup_status": {
            "backups_present": len(bak_files),
            "latest_backup": bak_files[-1].name if bak_files else None,
        },
        "storage_footprint": {
            "tmp_dir": _dir_stats(settings.TMP_DIR),
            "upload_dir": _dir_stats(settings.UPLOAD_DIR),
        },
        "retention_days": settings.RETENTION_DAYS,
    }
