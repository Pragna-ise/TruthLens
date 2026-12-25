# TruthLens 2.4 — Initial Devil's Advocate Repository Audit

**Date:** 2026-12-25  
**Baseline Audited:** `feature/truthlens-2.3-reliability` (commit `57c9b493f8810269f9a016d840b83715e4919016`), preserving `master` (`a2e5e45`, tag `v2.2-devils-advocate-verified`)  
**Target Working Branch:** `feature/truthlens-2.4-narrative-intelligence`  
**Pre-Upgrade Backup Verified:** `backups/truthlens_sqlite_20261225T090312Z.db` (`1,675,264` bytes, `PRAGMA integrity_check = ok`)

---

## 1. Executive Summary

This audit inspects the actual TruthLens 2.3 source code, dependency manifests, database layer, AI/ML pipelines, and frontend build artifacts prior to TruthLens 2.4 implementation. No prior documentation claims were accepted without direct verification against code and tool execution.

### Summary of Verified Working Baseline (v2.3)
- **FastAPI Backend (`backend/app/`)**: Modular v1 API (`/api/v1/*`) with JWT authentication, owner-scoped private investigations (`403` cross-user isolation), SSRF-hardened URL fetch, rate limiting, and 14 normalized SQLite/SQLAlchemy tables (Alembic head `0003_v23_indexes`).
- **Evidence Intelligence Engine (`verification_service.py`)**: 9-class non-binary verdict taxonomy, 7-dimension Evidence Sufficiency & Abstention engine, Evidence Conflict Graph (`conflict_graph_service.py`), Cross-Lingual EN/KN Consistency (`cross_lingual_service.py`), and source lineage clustering (`source_validation_service.py`).
- **Multimodal & Media Screening**: EasyOCR, Faster-Whisper/Whisper audio transcription, FFmpeg/OpenCV video frame extraction, YuNet + ELA + noise + EXIF signal-level forensic screening (honestly labeled as screening, not universal neural deepfake detection), and separated text/audio/face emotion analysis.
- **Regression Suites**: 37 automated backend tests (`test_truthlens_v2.py`, `v21`, `v22`, `v23`) and Vitest frontend tests passing on v2.3.

---

## 2. Verified TruthLens 2.3 Gaps Requiring TruthLens 2.4 Remediation

| ID | Area | Concrete Code/Tool Finding | Severity | User / Research Impact | v2.4 Remediation Plan |
|---|---|---|---|---|---|
| **B1** | Evidence Verification | `verification_service.py` checked proposition overlap (`prop_overlap < 0.34`) only for `is_fc_false` fact-checks, not symmetrically for `is_fc_true` or wire/statistical passages; claims sharing surface vocabulary with a different actor/proposition could match too loosely. | High | False `SUPPORTED` or `CONTRADICTED` verdict on vocabulary-similar but distinct claims. | Enforce entity/actor alignment & proposition overlap gating across both `rerank()` and `_evaluate_passage_stance()`, abstaining (`adds_context` / `INSUFFICIENT_EVIDENCE`) when actors or propositions diverge. |
| **B2** | EN/KN Bilingual Reliability | `FramingAdapterHead` remains EN-biased; Kannada IndicWhisper checkpoint is not installed locally; Kannada framing confidence is lower than English. | High | Language parity cannot be claimed honestly. | Preserve original Kannada text verbatim everywhere; mark uncertain cross-lingual equivalence explicitly; report EN and KN metrics separately in all v2.4 evaluations. |
| **B3** | Deepfake Screening | `deepfake_detector.onnx` is absent; current detector (`deepfake_service.py`) uses YuNet + ELA + high-frequency noise + EXIF + temporal variance heuristics with high false-negative rate on controlled splices and sensitivity to JPEG recompression. | High | Marketing as a neural deepfake detector would mislead users. | Retain explicit **Signal-Level Forensic Screening** label; audit pretrained neural ONNX/PyTorch candidates, license/hardware provenance, and document exact blocker if unvalidated. |
| **B4** | Emotion Analysis | Text/audio/face emotion channels are separated, but lack independent human-labeled EN/KN evaluation; Kannada relies on expanded lexical cues when neural model is unavailable. | Medium | Emotion estimates could be over-interpreted as psychological truth. | Keep strict modality separation, non-psychological disclaimer, and honest `PENDING EXTERNAL VALIDATION` status for human emotion benchmarks. |
| **B5** | Research Validation | 500-claim bilingual human-annotated benchmark schema/workflow exists, but zero external human annotators have labeled the 500 claims yet. | High (Research Gate) | Cannot claim real-world benchmark validation. | Maintain strict separation between controlled internal fixtures and external human benchmark; keep external benchmark `PENDING EXTERNAL VALIDATION`. |
| **B6** | Frontend Security Advisories | `npm audit` on `frontend/` reported **5 vulnerabilities**: `vite <=6.4.5` (**critical**), `react-router` / `react-router-dom` (**high**), `source-map-js` (**high**), `semver` (**moderate**). | Critical | Known dev/build server and router security advisories in `package-lock.json`. | Apply non-breaking `npm audit fix` (confirmed 0 vulnerabilities without `--force`), verify `esbuild`/Vite build and Vitest regression suite. |
| **B7** | Live RSS News Ingestion | `live_news_service.py` performed single-attempt fetches with no transient retry/backoff for HTTP `429` (`google_news_kn`) and no structured health classification distinguishing upstream `404` (`vijayakarnataka_kn`), upstream `403` (`pib_india`), and rate-limiting. | Medium | Transient 429 failures drop Kannada news silently; feed health diagnostics lack actionable categories. | Add bounded exponential backoff for `429`/`502`/`503`/`504`, structured `feed_health` classification, and honest upstream status reporting without inventing unverified feed URLs. |
| **B8** | Production Infrastructure | PostgreSQL server and Redis/Celery worker broker are not provisioned on this local Windows machine; SQLite + in-process rate limiter/jobs remain single-node. | High (Staging Gate) | Multi-worker production deployment cannot be certified locally. | Keep SQLite local dev zero-Docker; validate SQLAlchemy/Alembic migration `0004` portability; document PostgreSQL/Redis staging gate honestly as `BLOCKED` locally. |
| **B9** | Frontend Bundle Size | `frontend/src/App.jsx` statically imports all 12+ pages, producing a single ~1.0 MB production JS chunk (`dist/assets/index-*.js`). | Medium | Slow initial load on mobile and low-bandwidth networks. | Refactor `App.jsx` with `React.lazy()` + `<Suspense>` route-level code splitting for all pages and measure before/after chunk sizes. |
| **B10** | Evaluation DB Path Mismatch | `backend/.env` defines `DATABASE_URL=sqlite:///./data/truthlens.db`. `backend/app/db/database.py` resolved relative paths against `BACKEND_DIR` (`backend/data/truthlens.db`), whereas `scripts/backup_database.py`, `backend/alembic/env.py`, and `experiments/evaluate_truthlens_23_diagnostics.py` resolved against `PROJECT_ROOT` (`data/truthlens.db`). | High | Backups, migrations, and diagnostic scripts could inspect a different SQLite file than the live FastAPI server! | Introduce single canonical `settings.resolve_sqlite_path()` in `backend/app/core/config.py`, wire into `database.py`, `alembic/env.py`, `scripts/backup_database.py`, and all diagnostic scripts, and enforce with an automated consistency test. |

---

## 3. Architectural Readiness for TruthLens 2.4 Flagship Capabilities

Inspecting `backend/app/db/` and `backend/app/services/` confirms that **Narrative Evolution Intelligence**, **Information DNA (Story Origin Tracing)**, and the **Verdict Stability Explorer** can be cleanly layered onto the existing TruthLens architecture with **zero duplication** of existing ingestion or verification services:
- **Reuse:** `evidence_retrieval_service.fetch_external_article`, `claim_service`, `multilingual_service`, `cross_lingual_service`, `source_validation_service`, `live_news_service`, and `verification_service`.
- **Shared Schema Expansion (`0004_v24_narrative_and_dna.py`):** 6 normalized relational tables (`narrative_investigations`, `narrative_events`, `narrative_articles`, `narrative_claims`, `narrative_relationships`, `narrative_timeline_events`) supporting both SQLite and PostgreSQL with `user_id` ownership enforcement.
- **UI Integration:** Adding **Narrative Intelligence** (`/narrative-intelligence`) and **Information DNA** (`/information-dna`) as lazy-loaded routes with one-click cross-navigation, plus embedding the **Verdict Stability Explorer** directly in `InvestigationResultView.jsx`.
