"""
TruthLens 2.6 Optional Celery Background Worker Scaffold
--------------------------------------------------------
OPTIONAL multi-worker production adapter for Redis + Celery deployments.
Local development does NOT require Redis, Celery, or Docker — it uses the built-in
`live_ingestion_scheduler` thread and SQLite recovery automatically.

To run in a provisioned Redis + PostgreSQL staging environment:
  celery -A backend.app.workers.celery_app worker --loglevel=info
  celery -A backend.app.workers.celery_app beat --loglevel=info
"""

from __future__ import annotations

import os
from typing import Any, Dict

CELERY_BROKER_URL = os.getenv("CELERY_BROKER_URL", os.getenv("REDIS_URL", "")).strip()
CELERY_RESULT_BACKEND = os.getenv("CELERY_RESULT_BACKEND", CELERY_BROKER_URL).strip()

celery_app = None
CELERY_AVAILABLE = False

try:
    if CELERY_BROKER_URL:
        from celery import Celery  # type: ignore[import-not-found]

        celery_app = Celery(
            "truthlens_workers",
            broker=CELERY_BROKER_URL,
            backend=CELERY_RESULT_BACKEND or None,
        )
        celery_app.conf.update(
            task_serializer="json",
            accept_content=["json"],
            result_serializer="json",
            timezone="UTC",
            enable_utc=True,
            task_acks_late=True,
            worker_prefetch_multiplier=1,
            beat_schedule={
                "truthlens-poll-due-feeds": {
                    "task": "truthlens.poll_due_feeds",
                    "schedule": float(os.getenv("DEFAULT_RSS_POLL_SECONDS", "300")),
                }
            },
        )
        CELERY_AVAILABLE = True

        @celery_app.task(name="truthlens.poll_due_feeds")
        def poll_due_feeds_task() -> Dict[str, Any]:
            from ..services.live_ingestion_scheduler import live_ingestion_scheduler

            return live_ingestion_scheduler.run_cycle(only_due=True, max_per_provider=6)

        @celery_app.task(name="truthlens.process_article")
        def process_article_task(article_id: str) -> Dict[str, Any]:
            from ..services.live_news_service import live_news_service

            return live_news_service.process_article(article_id) or {"article_id": article_id, "status": "not_found"}
except Exception:
    celery_app = None
    CELERY_AVAILABLE = False


def get_worker_queue_status() -> Dict[str, Any]:
    return {
        "mode": "celery_redis" if CELERY_AVAILABLE else "local_in_process_scheduler",
        "celery_configured": bool(CELERY_BROKER_URL),
        "celery_available": CELERY_AVAILABLE,
        "note": (
            "Multi-worker Redis/Celery queue active."
            if CELERY_AVAILABLE
            else "Running zero-Docker local in-process scheduler with SQLite restart recovery. "
                 "Provision Redis + Celery for multi-worker production scale."
        ),
    }
