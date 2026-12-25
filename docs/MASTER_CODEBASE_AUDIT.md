# TruthLens Master Codebase Audit

**Audit Date:** 2026-12-23  
**Archive Audited:** `TruthLens_Upgraded_Peer_Review_Release.zip` (467 files, baseline Git commit `1cc3a86`)  
**Audited Working Copy:** `C:\Users\Pragna\.gemini\antigravity\scratch\TruthLens_2.0`

---

## 1. Executive Verdict

The supplied archive is **not production-ready** and exhibits severe discrepancies between its README/paper claims and its actual runtime code. While the repository contains genuine local datasets (72 broadcast transcripts and OCR files, 22 unique fact-checked claims duplicated into 66 rows, and 38 structured ground-truth evidence items across PIB, BOOM/IFCN, ClaimReview, data.gov.in, NCRB, police statements, and PTI/ANI wire references) and genuinely trained small PyTorch adapter heads on `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2`, **almost the entire user-facing verification, safety triage, Kannada ASR, forensics, affective analysis, and frontend fallback layer is simulated or keyword-hardcoded.**

### Critical Defects Summary

1. **Fabricated Verification Engine (`backend/app/services/triage_service.py`)**: All five claim arbitration branches are keyword `if/elif/else` rules that invent official-sounding citations (`IFCN_BLR_POL_*`, `PIB_GAZ_*`, `NAT_GOV_REC_*`), stamp today's date as `publication_date`, emit hardcoded confidence scores (`0.96`, `0.94`, `0.91`, `0.88`, `0.86`), fabricate `timestamp_offset` and `temporal_drift_warning`, and hardcode acoustic/forensic metrics (`face_synthesis_score=0.08`, `pitch_variance=54.2`).
2. **Fabricated Inference Fallbacks (`backend/app/services/inference_service.py`)**: If ML models fail to load, `verify_claim` silently returns `{"verdict": "supported", "confidence": 0.92}`, `predict_framing` returns `"Policy Discussion"` at `0.85`, and `compute_similarity` returns `0.88` / `is_same_story: True`.
3. **Unrelated Ground-Truth Fallback (`backend/app/routers/analyzer.py`)**: Line 77 (`or len(matched_gt) < 1`) and line 81 (`all_fc[:2]`) force the router to attach `all_fc[0]` to any unmatched query, declaring unrelated claims verified or contradicted against an arbitrary PIB record.
4. **Completely Stubbed Kannada Engine (`backend/app/services/ai4bharat_kannada_service.py`)**: Ignores its inputs and returns a single hardcoded Kannada sentence (`phonetic_confidence: 0.948`) and a hardcoded student loan waiver claim.
5. **Simulated Affective & Forensics Engines (`affective_service.py`, `api/v1/endpoints/forensics.py`, `ForensicsPage.jsx`)**: Checks for `cnn_lstm_model.pth` (using hardcoded personal laptop paths) without ever loading or running it, then returns keyword-hardcoded pitch, loudness, facial tension, and lip-sync numbers from text alone.
6. **Silent Frontend Fabrication (`frontend/src/services/api.js`, `frontend/src/utils/customNewsStore.js`)**: Every API call catches network errors and returns fabricated healthy states, fabricated verdicts, fabricated police advisories, and fake history records (`2026-09-07`).
7. **Zero Real Database Persistence (`api/v1/endpoints/history.py`)**: Investigation history is a 6-item hardcoded `DEMO_HISTORY` list; no SQLAlchemy models, migrations, or SQLite/PostgreSQL persistence exist despite Neo4j credentials being present in `.env`.
8. **Severe Research Integrity Issues**:
   - The `corpus_480` (480-pair), `N=1,500` retrieval pool, XNLI, M4FC/VERITE, and `n=120` UTI benchmarks in `src/validation/ablation_and_baselines.py` are **hardcoded Python dictionaries** — no 480-pair dataset exists in the repository.
   - `data/labeled/claim_verification_pairs.csv` has **66 rows, 0 Kannada claims (all 66 `en`), and only 22 unique claims duplicated 3x across channels**, causing severe train/test leakage under random StratifiedKFold (producing 100% clean accuracy, artificially degraded to 92.42% via validation Gaussian noise).
   - `experiments/csi_human_validation.py` **simulates** 3 "human annotators" using `rng.normal()` around the automated CSI formula.
   - `experiments/baselines/xlmr_large_crossencoder.py` hardcodes `xlm-roberta-large`, `mBERT`, `LaBSE`, `mSimCSE`, and `TruthLens` numbers.
9. **Security & Configuration Defects**:
   - `backend/.env` and `backend/.env.example` are byte-for-byte identical (SHA-256 `3abcf151b96c...`), meaning archive credentials were copied into `.env.example`.
   - Wildcard CORS `allow_origins=["*"]` combined with `allow_credentials=True` in `backend/app/main.py`.
   - Duplicate colliding route registrations (`sample_api.router` mounted at `/` and `/api`, colliding with `observatory.router`, `channels.router`, `clusters.router`, `factchecks.router`, and `validation.router`).
   - Hardcoded broken path `C:\Users\Pragna\.gemini\antigravity\scratch\narrativeflux` in `backend/app/routers/validation.py` and `C:\Users\Pragna\Downloads\TruthLens__Project` across all 14 files in `experiments/` and `src/validation/`.
   - Raw exception messages exposed to clients via `generic_exception_handler` and `audit.py`.
   - Missing `requirements.txt` despite `backend/Dockerfile` referencing `COPY requirements.txt .`.
   - Pre-built stale `frontend/dist/` bundle committed in the archive (including large `.mp4` and `.png` demo media).

---

## 2. Subsystem Architecture Audit

| Subsystem | Location | Reality vs. Claims | Health |
|---|---|---|---|
| **FastAPI Core** | `backend/app/main.py`, `core/config.py` | Loads settings as static `BaseModel` defaults (does not even read `.env`!); wildcard CORS; duplicate/colliding routes; unvalidated outbound HTTP in `/api/youtube-meta` and `/api/live-streams`. | **BROKEN / INSECURE** |
| **Claim Verification & Triage** | `triage_service.py`, `analyzer.py`, `api/v1/endpoints/audit.py` | Keyword-branch simulation in `triage_service`; first-record fallback in `analyzer.py`. No real claim extraction, retrieval, reranking, deduplication, or abstention engine. | **SIMULATED** |
| **ML Inference Layer** | `inference_service.py`, `src/inference/*.py`, `models/*` | Real PyTorch heads exist for `claim_verifier`, `framing_classifier`, and `sentence_embedder` on `paraphrase-multilingual-MiniLM-L12-v2` (cached locally). However, `inference_service.py` hides failures behind fixed fake predictions (`0.92`, `0.85`, `0.88`). | **PARTIALLY_IMPLEMENTED** |
| **Multimodal Processing** | `src/preprocessing/*`, `forensics.py`, `affective_service.py` | Offline preprocessing scripts exist (`transcriber.py`, `ocr_engine.py`, `frame_extractor.py`, `audio_extractor.py`), and `easyocr`, `whisper`, `cv2`, `librosa` are installed, but **none of them are wired to any backend upload endpoint**. Runtime forensics/affective endpoints are 100% hardcoded. | **SIMULATED (Runtime) / PARTIAL (Offline)** |
| **Kannada Support** | `ai4bharat_kannada_service.py`, `api/v1/endpoints/kannada.py` | Hardcoded stub returning one fixed Kannada sentence regardless of input. | **PLACEHOLDER / SIMULATED** |
| **Persistence & History** | `api/v1/endpoints/history.py` | Static 6-row `DEMO_HISTORY` list; zero database tables, zero migrations, zero saved investigations. | **PLACEHOLDER** |
| **Frontend Application** | `frontend/src/*` | 18+ pages and 20+ components structured as an overloaded broadcast telemetry dashboard with fake live TV streams, client-side fabricated verdicts (`api.js`, `customNewsStore.js`), and fake deepfake panels (`ForensicsPage.jsx`). | **SIMULATED / OVERLOADED** |
| **Research & Experiments** | `src/training/*`, `src/validation/*`, `experiments/*` | Mix of runnable scripts (with broken hardcoded paths) and hardcoded/simulated benchmark generators (`ablation_and_baselines.py`, `csi_human_validation.py`, `xlmr_large_crossencoder.py`). | **COMPROMISED INTEGRITY** |

---

## 3. Recommended Transformation Plan

Follow the 12-stage execution order:
1. Remove every fabricated verdict, hardcoded metric, silent fallback, and simulated endpoint from backend and frontend.
2. Harden security, secrets management (`.env.example` placeholders only), CORS, URL validation/SSRF guards, error handling, and clean route registration.
3. Build a real Evidence Intelligence Engine (claim extraction, hybrid BM25 + dense multilingual retrieval, cross-lingual English/Kannada comparison, NLI + lexical/entity verification, source independence/lineage tracking, Evidence Conflict Graph, and Evidence Sufficiency / Abstention).
4. Wire real local ML inference (`SentenceEmbedderInfer`, `ClaimVerifierInfer`, `FramingClassifierInfer`) with explicit health reporting and honest unavailable states.
5. Wire genuine multimodal upload pipelines (Image OCR via EasyOCR, Audio transcription via Whisper + librosa prosody where applicable, Video frame sampling + OCR + audio extraction when FFmpeg is present, with honest unavailable reporting otherwise).
6. Implement real relational persistence (SQLite/PostgreSQL-compatible SQLAlchemy + Alembic migrations) for investigations, claims, evidence sources, passages, verdicts, uploaded media, processing jobs, reports, reviews, and audit logs.
7. Rebuild the React + Vite frontend around a clean, trustworthy, accessible 8-view fact-checking SaaS UX powered strictly by real API responses.
8. Re-run honest, non-leaked research evaluations (separating the 66-row / 22-unique-claim dataset cleanly, running event-disjoint / claim-disjoint CV, and documenting the absence of any 480-pair dataset) and run a comprehensive automated pytest + frontend build verification suite.
