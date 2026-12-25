# TruthLens 2.3 — Final Devil's Advocate Report & Release Gate Verdict

**Date:** 2026-12-23  
**Git Branch:** `feature/truthlens-2.3-reliability` (preserves `master` at `a2e5e45` / `v2.2-devils-advocate-verified`)  
**Release Classification:** **Research Preview / Hardened Functional Prototype — NOT Production-Certified**  
**Production Release Tag Created?:** **No** (per Section 18/20 rules: Research & Production Gates G4, G5, G6, and G12 remain blocked or pending external validation).

---

## 1. Executive Reality Check: What Actually Works vs. What Is Incomplete

### What Was Already Working (v2.2 Baseline `a2e5e45`)
- 6-input Unified `Start Investigation` workflow (`/investigate`), 14-table SQLite persistence, Alembic `0001–0002`, real PyTorch MiniLM/NLI/Framing execution (`torch 2.13.0+cpu` + `torchvision 0.29.2+cpu`), EasyOCR (`en+kn`), OpenAI Whisper (`base`), `imageio-ffmpeg`, OpenCV YuNet ONNX + JPEG ELA screening, public RSS ingestion (`8–9/11` feeds), Wikimedia REST API, SSRF per-hop redirect validation, and dark-first React UI.

### What Was Broken in v2.2 & Repaired in TruthLens 2.3
1. **CRITICAL Security Fix (`AUD-01`):** `GET /investigations/{id}`, `GET /history`, `GET /deepfake/history`, `GET /emotion/history`, `GET /jobs`, and `GET /jobs/{id}` leaked private records (`user_id IS NOT NULL`) to anonymous/other users → **Fixed & verified (`403 Forbidden` / `401` / isolated lists in `test_truthlens_v23.py`).**
2. **Evidence Polarity & Stance Fix (`AUD-02`):** Unrelated GST/Budget fact-checks flipped stance polarity on drought-relief and capex claims due to one-sided token overlap & negation mismatches → **Fixed with symmetric Dice/F1 substantive proposition overlap + polarity comparison against `evaluated_claim`.**
3. **Claim Deduplication & Time-Sensitivity (`AUD-03`):** Added normalized sentence deduplication, `subject`/`predicate_action`, `requires_current_info`, and expanded Kannada/code-mixed lexicon + `language_stage_trace`.
4. **Citation Provenance (`AUD-04`):** Added `excerpt_provenance`, explicit `publication_date_display: "unknown"`, SSRF-safe `verify_live_excerpt(...)`, and UI provenance badges in `EvidenceCard.jsx`.
5. **Audio/Video Emotion Sync (`AUD-05`):** Wired Whisper `segments` into `/emotion/audio` and `/emotion/video` so `aligned_timeline` populates across all endpoints.
6. **Explainable Provenance-Tagged Reports (`AUD-06`):** Upgraded `report_service.py` so every Markdown report statement carries explicit `[USER_INPUT]`, `[RETRIEVED_EVIDENCE]`, `[MODEL_OUTPUT]`, `[HEURISTIC_SIGNAL]`, or `[SYSTEM_INFERENCE]` tags.
7. **DB Performance Indexes & Job Cancellation (`AUD-07`):** Added non-destructive Alembic migration `0003_v23_indexes.py` (8 indexes, user rows preserved) + owner-enforced `POST /api/v1/jobs/{job_id}/cancel`.
8. **5-Dimension Health & Real HTTP Monitoring (`AUD-08`):** Added `MonitoringMiddleware` (`X-Process-Time-Ms`, request counts, error rates, p50/p95 latency, disk usage, RSS health, backup status) and separated health dimensions in `/api/v1/health` (`TruthLens 2.3.0`).
9. **Automated Frontend Tests & Cancel UX (`AUD-10`):** Added Vitest + React Testing Library (`5/5` passed) and `AbortController` **Cancel Investigation** support in `StartInvestigationPage.jsx`.

---

## 2. Models, External Services & Measured Performance

### Models That Actually Ran vs. Unavailable
- **Ran Locally & Verified:** `paraphrase-multilingual-MiniLM-L12-v2`, `CrossLingualSentenceEmbedder` (`[1, 256]`), `ClaimInteractionHead`, `FramingAdapterHead`, `EasyOCR` (`en+kn`), `openai-whisper` (`base`), OpenCV `YuNet ONNX` (`face_detection_yunet_2023mar.onnx`), `librosa`, `imageio-ffmpeg`.
- **Unavailable / Pending:** Neural deepfake CNN (`models/deepfake_detector/model.onnx`), AI4Bharat `IndicWhisper` (`kn`), dedicated neural FER/SER emotion models.

### External Services Configured vs. Unconfigured
- **Live & Verified:** 11 Public RSS feeds (`8–9/11` `200 OK`; PIB `403`, Vijaya Karnataka `404`), Wikimedia REST API (`en`/`kn`), live article extractor.
- **Unconfigured / Blocked:** `GOOGLE_FACTCHECK_API_KEY`, `NEWS_API_KEY`, `SEARCH_API_KEY`, external PostgreSQL 15+ server, Redis/Celery cluster, licensed TV broadcast streams.

### Actual Measured Performance (`outputs/v23_performance_benchmark.json` & `outputs/v21_real_validation.json`)
- **Health Endpoint (`12` samples):** `p50 = 13.11 ms`, `p95 = 342.23 ms`.
- **Concurrent Claim Verification (`8` requests, `4` workers, lexical mode):** `8/8` HTTP `200 OK`, wall `1.902 s`, throughput `4.21 req/s`, `p50 = 956.02 ms`, `p95 = 963.27 ms`.
- **Claim Latency by Language (internal diagnostic):** EN avg `65.25 ms`, KN avg `72.11 ms`, Code-Mixed avg `105.75 ms`.
- **PyTorch Cold Load & Inference (from `v21_real_validation.json`):** Cold load `65.77 s` (`294.69 MB` peak traced memory); EN embedding `226.65 ms`, KN embedding `60.96 ms`.
- **Known False Positives & False Negatives:**
  - *Forensic Screening (`42` images, `outputs/v23_forensic_sensitivity_eval.json`):* **`0.0%` FP** across originals, Q=45 JPEG, 50% resize, blur, and noise; **`100.0%` TP** on Photoshop tag; **`33.3%` TP / `66.7%` FN** on controlled local splices.
  - *English vs Kannada Diagnostic (`outputs/v23_claim_and_bilingual_diagnostic.json`, internal only):* EN `6/8` (`75.0%` — `EN-4` mixed 2-claim article accurately returned `PARTIALLY_SUPPORTED`), KN `5/5` (`100.0%`), Code-Mixed `2/2` (`100.0%`); local `FramingAdapterHead` degrades on pure Kannada (`conf=0.23`).

---

## 3. Final 12-Gate Release Table (Section 20)

| Gate | Requirement | Final Status | Objective Evidence / Blocker |
|---|---|---|---|
| **G1** | Complete repository audit | **PASSED** | `docs/TRUTHLENS_23_INITIAL_REPOSITORY_AUDIT.md` (`11` code-verified findings `AUD-01..AUD-11`) |
| **G2** | Evidence retrieval and citation validation | **PARTIALLY PASSED** | Local 34-record corpus + 11 RSS feeds + Wikimedia REST + citation provenance verified; paid Google Fact Check / NewsAPI keys unconfigured |
| **G3** | Reliable claim extraction and abstention | **PASSED** | Deduplication, subject/predicate, `requires_current_info`, symmetric overlap fix, 6 sufficiency regimes, honest abstention verified (`37/37` pytest) |
| **G4** | Independent English/Kannada evaluation | **PENDING EXTERNAL VALIDATION** | Functional EN/KN/Code-mixed execution verified & harness ready, but 500-claim dual human annotation has `0/500` rows |
| **G5** | Deepfake evaluation | **BLOCKED** | Signal-level screening empirically audited (`66.7%` splice FN disclosed); neural FaceForensics++/DFDC ONNX checkpoint & dataset unavailable locally |
| **G6** | Emotion evaluation | **PENDING EXTERNAL VALIDATION** | Modality separation & Whisper/librosa timestamp alignment verified; human-labeled EN/KN broadcast emotion benchmark outstanding |
| **G7** | Six-input investigation workflow | **PASSED** | Text, URL, live RSS news item, image, audio, and video verified end-to-end with automatic routing, Cancel support, and persistence |
| **G8** | Security and privacy validation | **PARTIALLY PASSED** | Private-record `403`/list isolation (`AUD-01`), SSRF per-hop checks, magic-byte validation, privacy retention/erasure verified; `5` frontend `npm audit` dev advisories & prod TLS/Redis limiter outstanding |
| **G9** | Database and background processing validation | **PARTIALLY PASSED** | 14-table SQLite, non-destructive Alembic `0003` indexes, job cancellation, concurrency (`4.21 req/s`), online backups verified; live PostgreSQL 15+ & Redis/Celery workers blocked on external infra |
| **G10** | Regression and integration testing | **PASSED** | `37/37` backend pytest + `5/5` frontend Vitest + `npm run build` (`0` errors) + live browser verification |
| **G11** | Frontend usability and accessibility | **PARTIALLY PASSED** | `5/5` Vitest a11y/component tests, desktop & `390×844` mobile verified; route code-splitting (`1.01 MB` bundle) & external human usability testing outstanding |
| **G12** | Staging and external user acceptance testing | **BLOCKED** | Staging PostgreSQL/Redis environment & external human UAT participants unavailable locally |

---

## 4. Remaining Risks & Release Recommendation

- **Unresolved / Known Technical Risks:**
  1. `5` transitive dev-dependency npm advisories in `frontend/` (`npm audit`).
  2. Dead `vijayakarnataka_kn` RSS URL (`404`) and upstream PIB WAF (`403`).
  3. Local `ClaimInteractionHead` (22 unique claims) and `FramingAdapterHead` (English-biased) require bilingual retraining once annotated data exists.
  4. Single-node SQLite + in-process `BackgroundTasks` cannot recover mid-flight video jobs across crashes until Redis/Celery + PostgreSQL are deployed.
- **Recommendation:** Merge `feature/truthlens-2.3-reliability` only as a **Research Preview / Internal Pilot**; withhold a public production release tag until Gates **G4, G5, G6, and G12** are genuinely cleared with external human evaluation, staging infrastructure, and operator API credentials.
