# TruthLens — Production Deployment, Backup & Rollback Checklist

> **Honest Status:** Local SQLite single-node deployment is verified (`Level 2: Internally Tested Application`). Multi-worker PostgreSQL + Redis + ClamAV staging requires external infrastructure provisioning before declaring production readiness.

---

## 1. Database Backup & Restore (SQLite & PostgreSQL)

### Online Backup (Zero Downtime for SQLite)
```powershell
python scripts/backup_database.py
```
Outputs verified backup in `backups/truthlens_sqlite_<timestamp>.db` with `PRAGMA integrity_check = ok`.

### SQLite Restore Procedure
1. Stop the FastAPI backend server cleanly.
2. Copy the current DB aside (`copy backend\data\truthlens.db backend\data\truthlens.db.pre_restore`).
3. Restore verified backup (`copy backups\truthlens_sqlite_<timestamp>.db backend\data\truthlens.db`).
4. Verify `sqlite3 backend/data/truthlens.db "PRAGMA integrity_check;"` returns `ok`.
5. Restart `python backend/run_server.py` (automatically triggers `recover_unfinished_articles()`).

### Alembic Migration Upgrade & Rollback
```powershell
cd backend
python -m alembic upgrade head
# Rollback one revision cleanly (e.g. 0006 -> 0005):
python -m alembic downgrade -1
```

---

## 2. Production Staging Deployment Checklist

- [ ] Provision **PostgreSQL 15+** and set `DATABASE_URL=postgresql+psycopg2://...` using `deploy/production_postgres_redis.env.example`.
- [ ] Run `cd backend && alembic upgrade head` against PostgreSQL and verify all 29 tables + indexes.
- [ ] Provision **Redis 7+** (`REDIS_URL`, `CELERY_BROKER_URL`) and start Celery worker + Celery Beat (`celery -A backend.app.workers.celery_app worker` and `beat`).
- [ ] Set `ENABLE_BACKGROUND_INGESTION=false` on web API workers when Celery Beat handles polling.
- [ ] Provision **ClamAV (`clamd`)** on `CLAMAV_HOST:CLAMAV_PORT`, verify EICAR rejection and clean-file release.
- [ ] Generate a 64-byte random `SECRET_KEY`; lock `ALLOWED_ORIGINS` strictly to production HTTPS domains.
- [ ] Place reverse proxy (Nginx / Caddy) with TLS 1.3, HSTS, request body size caps (`25MB`), and SSE buffering disabled (`X-Accel-Buffering: no`).
- [ ] Populate and adjudicate the **500-example dual-human-annotated EN/KN benchmark** via `scripts/bilingual_annotation_cli.py`.
- [ ] Complete external security penetration test and load test under multi-worker concurrency before public launch.
