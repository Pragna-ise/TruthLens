# TruthLens 2.1 — Dependency & Runtime Environment Audit

**Date:** 2026-12-23  
**Runtime Audited:** Windows x86_64 | Python `3.14.6` | Node.js / Vite `6.4.3`

---

## 1. Backend Python Dependencies (`backend/requirements.txt`)

| Package | Verified Version / Status | Role in TruthLens 2.1 | Notes |
|---|---|---|---|
| `fastapi` + `uvicorn` + `pydantic` | Installed & verified | REST API v1, validation, OpenAPI | Zero deprecation blockers |
| `httpx` | Installed & verified | Async/sync SSRF-safe RSS & external API fetching | Verified live against 11 RSS endpoints |
| `sqlalchemy` | `2.1.10` (installed & verified) | Portable ORM metadata (14 tables) | PostgreSQL & SQLite compatible |
| `alembic` | `1.20.1` (installed & verified) | Schema migrations (`0001`, `0002`) | Full `upgrade/downgrade/upgrade` verified |
| `scikit-learn` + `numpy` + `scipy` | Installed & verified | TF-IDF, cosine similarity, numerical math | Fast CPU execution |
| `torch` | `2.13.0+cpu` (installed & verified) | MiniLM backbone, NLI, Framing, Whisper, EasyOCR | Works natively outside Windows AppContainer sandbox |
| `torchvision` | `0.29.2+cpu` (**repaired from `0.28.0`**) | Required by `transformers` & `easyocr` | Resolved `operator torchvision::nms does not exist` |
| `transformers` | Installed & verified | Local MiniLM-L12-v2 loading (`199/199` weights) | Offline mode verified |
| `opencv-python` + `Pillow` | Installed & verified | YuNet ONNX face detection, ELA, video sampling | `models/face_detection_yunet_2023mar.onnx` active |
| `easyocr` | Installed & verified | English + Kannada OCR with bounding boxes | Verified on real NDTV & TV9 frames |
| `librosa` | Installed & verified | Audio prosody, 120-pt waveform, 16 kHz Whisper input | Works without external `ffmpeg` on PATH |
| `openai-whisper` | Installed & verified | Speech-to-text transcription (`base`) | Verified end-to-end on English & Kannada audio |
| `imageio-ffmpeg` | Installed (`ffmpeg-win-x86_64-v9.0.2.exe`) | Portable FFmpeg binary for video audio extraction | Auto-discovered by `VideoAnalysisService` |
| `pytest` | `9.1.1` (installed & verified) | Automated backend test suite | `29/29` passed |

---

## 2. Frontend Dependencies (`frontend/package.json`)

| Package | Role | Verification |
|---|---|---|
| `react` + `react-dom` + `react-router-dom` | SPA routing across 12 views | Verified via `npm run build` & live UAT |
| `vite` (`6.4.3`) | Dev server (`127.0.0.1:5173`) & production bundler | `2,678+` modules built with `0` errors |
| `framer-motion` | Purposeful page/card/drawer transitions respecting `prefers-reduced-motion` | Installed & verified |
| `recharts` | Interactive data-backed charts (Overview + 7-cat Emotion distribution) | Installed & verified |
| `lucide-react` | Crisp vector iconography across sidebar & cards | Installed & verified |

---

## 3. External & Optional Dependencies (Honest Status)

| Dependency | Status | Impact if Absent |
|---|---|---|
| PostgreSQL 15+ server + `psycopg` | Not installed on local Windows host | App runs fully on SQLite locally; migrations are PostgreSQL-ready |
| Redis + Celery | Optional for multi-worker production | Single-node dev uses DB-backed FastAPI `BackgroundTasks` |
| `GOOGLE_FACTCHECK_API_KEY` / `NEWS_API_KEY` | User-provided secret (not configured) | Public RSS feeds still operate live; API connectors return honest `unconfigured` |
| `models/deepfake_detector/model.onnx` | Pending trained FaceForensics++/DFDC checkpoint | YuNet + ELA + Noise + EXIF + Temporal forensics remain fully operational |
| IndicWhisper (`kn`) checkpoint | Pending external model download | Whisper `base` runs; high-accuracy native Kannada ASR requires IndicWhisper |
