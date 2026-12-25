# TruthLens 2.5 — Database & Background Processing Report (Part 8)

**Date:** 2026-12-25

---

## 1. Additive Zero-Data-Loss Schema (`0005_v25_live_news_and_community_signal.py`)

- Preserves all 20 prior tables (including existing `investigations` and `narrative_investigations` Information DNA rows) with zero destructive drops.
- Adds 9 portable SQLite + PostgreSQL tables (total **29 tables**): `news_sources`, `source_health_history`, `live_article_processing`, `live_events`, `community_reports`, `community_report_private_meta`, `community_attachments`, `community_report_reviews`, `community_news_matches`.
- Non-destructive Alembic `0004 -> 0005` upgrade and `0005 -> 0004` rollback verified automatically in `test_alembic_0004_to_0005_non_destructive_upgrade_and_rollback` with existing data preserved intact.

---

## 2. Reliable Background Processing Without Mandatory Docker

- **Lifespan Scheduler (`live_ingestion_scheduler.py`):** Starts inside FastAPI's `lifespan` context manager (controllable via `ENABLE_BACKGROUND_INGESTION`), shuts down gracefully on process termination via `threading.Event`.
- **Restart Recovery:** On startup and every cycle, `recover_unfinished_articles()` queries `live_article_processing` for `pending`, interrupted `processing`, or retryable `failed` (`attempts < 3`) rows — plus any legacy `live_news_items` lacking a processing record — and completes DB-only verification & community matching automatically. Verified `recovered_completed = 11` in `outputs/v25_live_and_community_eval.json`.
- **Idempotency & Duplicate Prevention:** Non-blocking cycle mutex (`_cycle_lock`) prevents overlapping poll runs; article `content_hash` skips unchanged re-processing; `UNIQUE(report_id, article_id)` on `community_news_matches` prevents duplicate match rows.
- **Multi-Worker Staging Boundary:** Single-node SQLite + in-process scheduler works cleanly without Docker for local/small deployments; multi-worker horizontal production deployments require an external PostgreSQL server + Redis/Celery broker (marked **`BLOCKED`** locally).
