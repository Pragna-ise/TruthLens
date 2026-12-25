# TruthLens 2.3 — Database, Background Processing & Scalability Audit

**Date:** 2026-12-23 · **Branch:** `feature/truthlens-2.3-reliability`  
**Core Files:** `backend/app/db/database.py`, `sqlalchemy_models.py`, `backend/alembic/versions/0001..0003`, `history_service.py`, `scripts/backup_database.py`  
**Artifact:** `outputs/v23_performance_benchmark.json`

---

## 1. Schema, Indexes & Non-Destructive Alembic Migrations

- **14 Relational Tables:** `users`, `investigations`, `claims`, `evidence_sources`, `evidence_passages`, `verdicts`, `reports`, `uploaded_media`, `processing_jobs`, `human_reviews`, `audit_logs`, `live_news_items`, `deepfake_analyses`, `emotion_analyses`.
- **New Migration `0003_v23_indexes.py`:** Adds 8 composite & lookup indexes (`ix_investigations_user_created`, `ix_investigations_verdict`, `ix_claims_investigation_id`, `ix_evidence_passages_inv_id`, `ix_live_news_lang_pub`, `ix_processing_jobs_status_user`, `ix_deepfake_user_created`, `ix_emotion_user_created`).
- **Data Preservation Verified:** Automated test `test_aud07_alembic_0003_non_destructive_migration_preserves_user_data` migrates a fresh DB to `0002`, inserts a live row, upgrades to `0003` (`head`), and asserts both row preservation (`COUNT == 1`) and index creation.

---

## 2. Background Jobs Architecture & Local vs. Production Separation

- **Local Development Mode (Zero Docker / Zero Redis Required):** FastAPI `BackgroundTasks` backed by the persistent `processing_jobs` table (`queued` → `processing` → `completed` / `failed` / `cancelled`).
- **TruthLens 2.3 Job Upgrades:**
  - Owner-enforced `GET /api/v1/jobs`, `GET /api/v1/jobs/{job_id}`, and new `POST /api/v1/jobs/{job_id}/cancel` (`403` across users).
  - Safe synchronous temp-file unlinking in `finally` blocks preventing media accumulation on disk (`tmp_dir: 0 files, 0 bytes` verified live).
- **Production Scaling Gap (Honest Blocker):** In-process `BackgroundTasks` does not recover mid-flight jobs across worker restarts or coordinate across multi-worker Gunicorn/Uvicorn pods. Production multi-worker deployments require Redis + Celery/RQ workers (not installed on local Windows host).

---

## 3. Actual Measured Performance & Backup Results (`outputs/v23_performance_benchmark.json`)

Measured on local Windows CPU workstation under concurrent load (`ENABLE_ML_MODELS=false`):
- **`GET /api/v1/health` (12 samples):** `p50 = 139.93 ms`, `p95 = 4429.47 ms` (under heavy simultaneous pytest/Vitest CPU contention).
- **Concurrent Claim Verification (`8` requests across `4` worker threads):**
  - Success rate: **`8 / 8` (`100%` HTTP `200 OK`, zero SQLite lock failures)**.
  - Wall time: `17.121 s` · Throughput: `0.47 req/s` · `p50 = 8737.95 ms`, `p95 = 9116.64 ms` (note: measured while parallel pytest & Vitest were saturating CPU).
- **Python Traced Memory Delta:** Current `2.02 MB`, Peak `2.95 MB` (lexical mode); Peak `294.69 MB` when all 4 PyTorch MiniLM/NLI/Framing models are loaded (`outputs/v21_real_validation.json`).
- **Zero-Docker Backup Utility (`scripts/backup_database.py`):** Verified SQLite online `.backup()` + `PRAGMA integrity_check=ok` in `test_truthlens_v22.py`. PostgreSQL `pg_dump --format=custom` is supported via CLI when `DATABASE_URL` starts with `postgresql`.

---

## 4. Gate G9 Verdict

- **Gate G9 (Database & Background Processing Validation):** **`PARTIALLY PASSED`** — SQLite 14-table persistence, non-destructive Alembic `0001→0003` migrations, concurrency, job cancellation, and verified online backups passed; live external PostgreSQL 15+ staging and Redis/Celery worker restart recovery remain **`BLOCKED`** on external staging infrastructure.
