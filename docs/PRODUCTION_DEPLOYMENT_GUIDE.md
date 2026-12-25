# TruthLens 2.1 — Production Deployment & Operations Guide (Zero-Docker Native)

**Date:** 2026-12-23  
**Architecture:** FastAPI (Python 3.14) + React/Vite SPA + PostgreSQL (production) / SQLite (local dev) + Alembic Migrations + Optional Redis/Celery Worker Queue

---

## 1. Environment Preparation (No Docker Required)

### Backend Setup
```powershell
cd C:\Users\Pragna\.gemini\antigravity\scratch\TruthLens_2.0
python -m pip install -r backend\requirements.txt
# Ensure PyTorch & TorchVision versions match cleanly (verified: torch 2.13.0+cpu + torchvision 0.29.2+cpu)
```

### Configuration (`backend/.env`)
Copy `backend/.env.example` to `backend/.env` and set production values:
- `ENVIRONMENT=production`
- `SECRET_KEY=<64-char cryptographically random hex string>` (NEVER use default dev secret)
- `ALLOWED_ORIGINS=https://your-truthlens-domain.org` (never wildcard `*` when credentials are enabled)
- `DATABASE_URL=postgresql+psycopg://truthlens:<password>@<db-host>:5432/truthlens` (or `sqlite:///./data/truthlens.db` for single-node local dev)
- `ENABLE_ML_MODELS=true`
- Optional external evidence APIs: `GOOGLE_FACTCHECK_API_KEY`, `NEWS_API_KEY`, `SEARCH_API_KEY`

---

## 2. Database & Alembic Migration Workflow (PostgreSQL & SQLite)

TruthLens 2.1 uses 14 relational tables managed cleanly by Alembic (`backend/alembic/versions/0001_initial_schema.py` and `0002_v21_intelligence_tables.py`).

### Verified Migration Lifecycle
Tested end-to-end on a fresh database (`upgrade head` → `downgrade base` → `upgrade head`, exit code `0`):
```powershell
cd C:\Users\Pragna\.gemini\antigravity\scratch\TruthLens_2.0\backend
# Apply all migrations to target DATABASE_URL
python -m alembic upgrade head

# Verify rollback strategy (downgrade one revision or to base)
python -m alembic downgrade -1
python -m alembic upgrade head
```

### PostgreSQL Production Validation Notes
- SQLAlchemy ORM models (`backend/app/db/sqlalchemy_models.py`) and Alembic migrations (`0001`, `0002`) use portable SQLAlchemy types (`String`, `Text`, `Integer`, `Float`, `Boolean`, `DateTime`) compatible with PostgreSQL 15+ via `psycopg` or `psycopg2-binary`.
- **Current Host Status:** Local SQLite full migration cycle, concurrent threads (6 parallel write requests), transaction integrity, and user isolation (`mine_only=true`) were executed and verified (`29/29` pytest pass). Live PostgreSQL server validation is **Pending external PostgreSQL instance** (not installed on this Windows workstation).

---

## 3. Multi-Worker Durable Background Queue (Media Jobs)

- **Single-Node Local Dev:** Uses FastAPI `BackgroundTasks` backed by the persistent `processing_jobs` database table (job status survives API restarts).
- **Multi-Worker Production:** For deployments running multiple Uvicorn/Gunicorn workers (`--workers 4`), install Redis (`redis>=5.0`) and Celery/RQ so video OCR, Whisper transcription, and deepfake temporal scans execute in dedicated worker processes rather than in-process threads.

---

## 4. Building & Running the Application

### Frontend Production Build
```powershell
cd C:\Users\Pragna\.gemini\antigravity\scratch\TruthLens_2.0\frontend
npm install
npm run build
# Production bundle emitted to frontend/dist/
```

### Starting Local Development Servers
```powershell
# Terminal 1 — Backend API (http://127.0.0.1:8000, docs at /docs)
cd C:\Users\Pragna\.gemini\antigravity\scratch\TruthLens_2.0
python backend/run_server.py

# Terminal 2 — Frontend UI (http://127.0.0.1:5173)
cd C:\Users\Pragna\.gemini\antigravity\scratch\TruthLens_2.0\frontend
npx vite --host 127.0.0.1 --port 5173 --strictPort
```

### Reverse Proxy & TLS (Production)
Serve `frontend/dist/` via Nginx/Caddy over HTTPS (TLS 1.3), reverse-proxy `/api/` to `http://127.0.0.1:8000`, enforce `client_max_body_size 25m` matching `MAX_UPLOAD_SIZE_MB=25`, and rotate `SECRET_KEY` and API keys via environment secrets manager.

---

## 5. Backup, Recovery & Health Monitoring

- **Health Endpoints:**
  - `GET /api/v1/health` — Live DB connectivity, 14-table count, verified corpus size, ML model availability.
  - `GET /api/v1/system/models` — Detailed backbone/embedder/NLI/framing/OCR/ASR/FFmpeg/YuNet status.
  - `GET /api/v1/news/status` — Live RSS / NewsAPI / FactCheck provider connectivity & last refresh timestamp.
- **Backup Strategy:**
  - PostgreSQL: Scheduled daily `pg_dump --format=custom` + WAL archiving to encrypted off-host storage; verify quarterly restore into staging.
  - SQLite (local): Online backup via `sqlite3 data/truthlens.db ".backup backup.db"` (never raw file copy under active writes).
- **Pre-Production Blockers (Honest Disclosure):**
  1. Live PostgreSQL server staging test still pending an external PostgreSQL host.
  2. External paid/keyed search APIs (`NEWS_API_KEY`, `GOOGLE_FACTCHECK_API_KEY`) require operator credentials.
  3. 500-claim independent bilingual human benchmark is pending human annotation.
  4. Dedicated neural deepfake classifier checkpoint (`models/deepfake_detector/model.onnx`) is pending trained weights.
