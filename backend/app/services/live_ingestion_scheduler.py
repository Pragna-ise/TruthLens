"""
TruthLens 2.5 Background Live Ingestion & Recovery Scheduler (Parts 2 & 8)
------------------------------------------------------------------------
Zero-Docker durable background worker running inside FastAPI lifespan:
  - Recovers interrupted/pending `live_article_processing` jobs automatically on startup.
  - Polls due `news_sources` according to each source's configured `poll_interval_seconds`.
  - Prevents overlapping duplicate poll cycles via a non-blocking mutex lock.
  - Expires stale community reports past retention window.
  - Shuts down gracefully on server stop without corrupting SQLite/PostgreSQL transactions.
"""

from __future__ import annotations

import logging
import threading
from datetime import datetime, timezone
from typing import Any, Dict, Optional

from ..core.config import settings
from .article_emotion_service import article_emotion_service
from .community_signal_service import community_signal_service
from .live_news_service import live_news_service

logger = logging.getLogger("truthlens.scheduler")


class LiveIngestionScheduler:
    """Reliable single-node background ingestion loop with restart recovery & idempotent locking."""

    def __init__(self, tick_seconds: float = 30.0):
        self.tick_seconds = tick_seconds
        self._stop_event = threading.Event()
        self._cycle_lock = threading.Lock()
        self._thread: Optional[threading.Thread] = None
        self._started_at: Optional[str] = None
        self._last_cycle_at: Optional[str] = None
        self._last_recovery: Optional[Dict[str, Any]] = None
        self._cycles_completed = 0
        self._last_error: Optional[str] = None

    def start(self) -> None:
        if not settings.ENABLE_BACKGROUND_INGESTION:
            logger.info("Background live news ingestion disabled via ENABLE_BACKGROUND_INGESTION=false.")
            return
        if self._thread and self._thread.is_alive():
            return
        self._stop_event.clear()
        self._started_at = datetime.now(timezone.utc).isoformat()
        self._thread = threading.Thread(target=self._run_loop, name="truthlens-live-ingestion", daemon=True)
        self._thread.start()
        logger.info("TruthLens 2.5 Live Ingestion Scheduler started (tick=%.1fs).", self.tick_seconds)

    def stop(self) -> None:
        self._stop_event.set()
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=4.0)
        logger.info("TruthLens 2.5 Live Ingestion Scheduler stopped cleanly.")

    def run_cycle(self, only_due: bool = True, max_per_provider: int = 6) -> Dict[str, Any]:
        """Run one idempotent, lock-guarded ingestion + recovery cycle."""
        if not self._cycle_lock.acquire(blocking=False):
            return {"status": "skipped_cycle_already_running"}
        try:
            rec = live_news_service.recover_unfinished_articles(max_batch=20)
            self._last_recovery = rec
            rep = live_news_service.refresh_live_feeds(max_per_provider=max_per_provider, only_due=only_due, run_processing=True)
            emo_backfill = article_emotion_service.process_pending_articles(limit=40, publish_events=True)
            expired = community_signal_service.expire_old_reports()
            self._cycles_completed += 1
            self._last_cycle_at = datetime.now(timezone.utc).isoformat()
            self._last_error = None
            return {
                "status": "completed",
                "cycle": self._cycles_completed,
                "recovered": rec,
                "refresh": rep,
                "article_emotion_backfill": emo_backfill,
                "community_reports_expired": expired,
            }
        except Exception as exc:
            self._last_error = f"{type(exc).__name__}: {str(exc)[:180]}"
            logger.warning("Background ingestion cycle error: %s", self._last_error)
            return {"status": "error", "error": self._last_error}
        finally:
            self._cycle_lock.release()

    def _run_loop(self) -> None:
        # 1. Immediate restart recovery for any unfinished articles from prior process
        try:
            self._last_recovery = live_news_service.recover_unfinished_articles(max_batch=25)
        except Exception as exc:
            self._last_error = f"startup_recovery:{type(exc).__name__}"

        # 2. Periodic poll loop respecting per-source intervals
        while not self._stop_event.is_set():
            self.run_cycle(only_due=True, max_per_provider=6)
            self._stop_event.wait(self.tick_seconds)

    def get_status(self) -> Dict[str, Any]:
        return {
            "enabled": settings.ENABLE_BACKGROUND_INGESTION,
            "running": bool(self._thread and self._thread.is_alive()),
            "started_at": self._started_at,
            "last_cycle_at": self._last_cycle_at,
            "cycles_completed": self._cycles_completed,
            "tick_seconds": self.tick_seconds,
            "last_recovery": self._last_recovery,
            "last_error": self._last_error,
            "processing_queue": live_news_service.get_processing_counts(),
            "architecture_note": "Zero-Docker durable SQLite/PostgreSQL job recovery worker; Redis/Celery optional for multi-worker horizontal scaling.",
        }


live_ingestion_scheduler = LiveIngestionScheduler()
