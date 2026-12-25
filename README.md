# TruthLens 2.8 — Unified Multimodal Verification, Emotion Intelligence & Live News Platform (Level 2: Internally Tested Application)

TruthLens is an evidence-first, multilingual (**English & Kannada / ಕನ್ನಡ**) news intelligence, unified multimodal verification, provenance tracing, and standalone emotion analysis platform built with **FastAPI**, **React/Vite**, **Framer Motion**, **SQLAlchemy/Alembic**, **OpenCV YuNet ONNX**, **EasyOCR**, **OpenAI Whisper**, **imageio-ffmpeg**, and **librosa**.

> **Honest Maturity Classification:** **Level 2 — Internally Tested Application** *(NOT Research-Validated or multi-worker Production-Ready while the 500-claim dual-human-annotated EN/KN benchmark, live ClamAV daemon, IndicWhisper Kannada weights, neural deepfake ONNX checkpoint, and external PostgreSQL/Redis staging remain external blockers).*
> **Core Principle:** Verify text, images, videos, and URLs strictly against stored published news with honest abstention whenever evidence is insufficient; keep Live News, anonymous Community Signals, Information DNA provenance, and Emotion Intelligence strictly separated; never fabricate evidence, verdicts, origins, or neutral emotion fallbacks.

---

## Exact 10 Retained Product Sections (TruthLens 2.8)

1. **Dashboard (`/`):** Live SSE status pill, 4 real-data telemetry KPIs, prominent two-column **`How TruthLens Works`** section with original 12-second muted H.264 walkthrough video (play/pause, mute/unmute, WebVTT captions), and real category breakdown.
2. **Live News (`/live-news`):** Automatically polls **19** verified English & Kannada RSS feeds (**14** independent healthy original publishing organizations including `Deccan Herald`, `Mint`, `NDTV`, `Vishvas News`, `Times of India Bengaluru`, `TV9 Kannada`, `Public TV Kannada`, `Vijayavani`, `The Hindu`, `The Indian Express`, `BBC News`, `Alt News`, `Factly`, and `OneIndia Kannada`) with live Server-Sent Events (`GET /api/v1/live/events`) and automatic strict DB-only claim verification.
3. **Multimodal Verification (`/multimodal-verify`, `/api/v1/multimodal/verify/{text,image,video,url}`):** ONE consolidated verification workspace supporting **Text**, **Images & Screenshots** (OCR, EXIF, 64-bit `dHash` duplicate screening, Signal-Level forensics), **Videos & Clips** (bounded keyframes, scene timestamps, frame OCR, `imageio_ffmpeg` audio extraction, Whisper ASR, reused-footage `dHash`), and **Article / Media URLs** (SSRF + redirect hop validation, `robots.txt` compliance, paywall recovery, self-URL exclusion) — strictly verified against stored TruthLens published news (`live_news_items`).
4. **Emotion Intelligence (`/emotion`, `/api/v1/emotion/*`):** Standalone, strictly separated emotional-signal analyzer (`truth_verdict_generated: False`) that always displays **3 separate modalities** (`Textual`, `Vocal` with separate transcript & measured RMS waveform, and `Visible Facial-Expression` landmarks), never silently substitutes `Neutral` for missing modalities, and supports JSON & CSV export.
5. **Evidence Explorer (`/evidence-explorer`, `/api/v1/evidence/explorer`):** Unified searchable inspection workspace separating Published News Evidence, unverified Community Leads, Information DNA Provenance, and the Primary Reference Archive.
6. **Information DNA (`/information-dna`, `/api/v1/dna/*`):** Story origin tracing, agency syndication detection, and independent reporting path separation (provenance metadata, never proof of truth).
7. **Community Signals (`/community-evidence`, `/api/v1/community/*`):** Privacy-segregated anonymous EN/KN reporting with quarantine-first optional ClamAV scanning, EXIF stripping, and delayed news matching.
8. **Investigation History (`/history`):** Owner-scoped searchable archive of saved investigations, claim-level verdicts, human reviews, and shareable reports.
9. **System Health (`/system-health`):** Operational diagnostics including integrated **Publisher & Source Diversity Evaluation** (unique parent organizations vs feed count, HHI concentration, Kannada share), managed feed health, dead-letter recovery, ClamAV status, and benchmark readiness.
10. **Settings (`/settings`):** Backend/ML capability diagnostics, privacy/retention controls, and optional account authentication.

---

## Exact Local Setup & Run Commands (Zero Docker Required)

### 1. Backend Setup & Migrations
```powershell
cd C:\Users\Pragna\.gemini\antigravity\scratch\TruthLens_2.0
python -m pip install -r backend\requirements.txt
copy backend\.env.example backend\.env   # Set SECRET_KEY and optional API keys
cd backend; python -m alembic upgrade head; cd ..
```

### 2. Run Live Backend API (`http://127.0.0.1:8000`)
```powershell
cd C:\Users\Pragna\.gemini\antigravity\scratch\TruthLens_2.0
python backend/run_server.py
```

### 3. Run Frontend UI (`http://127.0.0.1:5173`)
```powershell
cd C:\Users\Pragna\.gemini\antigravity\scratch\TruthLens_2.0\frontend
npm install
npx vite --host 127.0.0.1 --port 5173 --strictPort
```

### 4. Run Automated Tests, Evaluations & Production Build
```powershell
# Full Backend Regression Suite (66 tests across v2.0–v2.8)
cd C:\Users\Pragna\.gemini\antigravity\scratch\TruthLens_2.0
python -m pytest backend/tests/ -q

# Frontend Tests (8 Vitest tests), Production Build & Audit
cd frontend
npm test -- --run
npm run build
npm audit --omit=dev
cd ..

# TruthLens 2.8 Reliability, Controlled Emotion & Publisher Diversity Evaluation
python experiments/evaluate_truthlens_28_reliability.py

# Regenerate Original Muted Walkthrough Videos
python scripts/generate_product_walkthrough_videos.py

# Zero-Docker Online SQLite/PostgreSQL Backup
python scripts/backup_database.py
```

---

## Key Audit & Readiness Reports (`docs/`)
- `docs/TRUTHLENS_28_FINAL_DEVILS_ADVOCATE_REPORT.md`
- `docs/TRUTHLENS_27_FINAL_READINESS_AND_CLEANUP_REPORT.md`
- `docs/TRUTHLENS_26_FINAL_DEVILS_ADVOCATE_REPORT.md`
- `docs/CLAMAV_AND_MODEL_SETUP_GUIDE.md`
- `docs/PRODUCTION_DEPLOYMENT_CHECKLIST.md`
