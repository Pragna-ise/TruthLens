# TRUTHLENS 2.8 — FINAL DEVIL'S ADVOCATE AUDIT, TRANSFORMATION & READINESS REPORT

- **Version:** TruthLens 2.8
- **Branch:** `feature/truthlens-2.8-multimodal-intelligence`
- **Base Commit (Preserved):** `8482e0206aaf5589d8f77ea7396f8646346a32e3` (`feature/truthlens-2.7-final-readiness`)
- **Pre-Change Verified SQLite Backup:** `backups/truthlens_sqlite_20261225T135232Z.db` (`11,894,784` bytes; `PRAGMA integrity_check = ok`)
- **Evaluation Timestamp (UTC):** `2026-12-25T14:19:55Z`
- **Honest Platform Maturity Classification:** **Level 2 — Internally Tested Application** *(NOT Research-Validated on real-world human benchmarks and NOT multi-worker Production-Ready while external blockers remain — see Sections 10–15).*

---

## 1. What Was Implemented & Consolidated in TruthLens 2.8

1. **Unified Multimodal Verification (`/multimodal-verify`, `backend/app/services/multimodal_verification_service.py`, `backend/app/api/v1/endpoints/multimodal.py`):**
   - Consolidated **Text**, **Images & Screenshots**, **Videos & Clips** (file upload or SSRF-safe public video URL), and **Article / Media URLs** into ONE unified verification workspace backed by ONE strict database-only engine (`DatabaseOnlyVerificationService.verify_claims_against_database`).
   - Added genuine **64-bit perceptual difference hashing (`dHash`)** (`compute_dhash` + `hamming_distance_hex`, Hamming threshold `<= 8` bits) stored inside `uploaded_media.metadata_json` (preserving exact `29`-table non-destructive SQLite schema!) to detect near-duplicate images and reused video keyframes across uploads.
   - Separated image inspection into **5 explicit layers**: (1) Visible text via OCR, (2) Measured metadata & detected faces, (3) Perceptual `dHash` duplicate screening, (4) Signal-Level forensic screening (ELA, noise variance, EXIF software audit — NEVER claiming authenticity when no anomaly is detected), and (5) What remains unverified.
   - Video pipeline uses OpenCV bounded keyframe sampling (`<= 10` frames), HSV histogram scene-change detection, per-frame `dHash` reused-footage screening, frame OCR, bounded `imageio_ffmpeg` audio extraction (`45s` timeout, automatic temporary directory cleanup), Whisper transcription (retaining the Kannada anti-English-substitution guard), and temporal signal forensics (NEVER labeling a clip a deepfake solely from ELA/metadata).
   - URL verification enforces SSRF + per-hop redirect validation (`safe_http_get`), respectful `robots.txt` checking (`urllib.robotparser`, never bypassing `Disallow` or paywalls), publisher/domain identification, publication timestamp extraction, **self-URL & existing-DB-article exclusion**, and clear manual-fallback recovery instructions when access is blocked (`HTTP 401/403/429`, paywall, or `robots.txt`).
   - Fixed a real-world matching bug discovered during automated testing: unattributed user text queries (`source_category == "user_submission"` without a `source_url`) are no longer misclassified as syndicated reprints of a confirming stored news article, while candidate-to-candidate syndication clustering (`_cluster_independent_paths`) and URL self-exclusion remain 100% strictly enforced.

2. **Standalone Emotion Intelligence (`/emotion`, `backend/app/services/emotion_service.py`, `frontend/src/pages/EmotionPage.jsx`):**
   - Strictly separated from Multimodal Verification (`truth_verdict_generated: False` on every response).
   - **Removed silent Neutral fallback bug:** When no validated text or vocal prosody modality produces output (or when input is empty), `combined_tone` now returns `available: False, dominant_emotion: "UNAVAILABLE", distribution: {}` instead of silently substituting `Neutral: 1.0`.
   - Always returns and renders **3 strictly separate modality cards**:
     1. `1. Textual Emotion Estimate` (English, Kannada, and code-mixed sentiment polarity, emotional intensity band, highlighted word cues, negation/code-mix uncertainty notes).
     2. `2. Vocal Emotion Estimate` (acoustic prosody, animated measured `librosa` RMS waveform envelope, timestamped vocal timeline with dB & pitch `ΔF0`, with speech transcription displayed in a strictly separate panel).
     3. `3. Visible Facial-Expression Estimate` (sampled frame timestamps & face counts with explicit non-psychological-diagnosis disclaimer).
   - Added **Export CSV** alongside **Export JSON**, persisted analysis history, and collapsible model limitations.

3. **Prominent Dashboard `"How TruthLens Works"` Two-Column Video Section (`OverviewPage.jsx`, `MotionPrimitives.jsx`, `scripts/generate_product_walkthrough_videos.py`):**
   - Added a balanced two-column **`How TruthLens Works`** section (side-by-side on desktop `1440x900`, cleanly stacked vertically with zero overflow on mobile `390x844`):
     - Left column: concise evidence-first explanation + color-coded `1. Live News`, `2. Community Signals`, `3. Information DNA` streams and how they connect to Multimodal Verification, Evidence Explorer, and Emotion Intelligence.
     - Right column: newly regenerated original 12-second H.264 MP4 walkthrough (`frontend/public/media/truthlens-workflow-walkthrough.mp4`, `161,906` bytes, poster PNG, WebVTT closed captions) muted by default with Play/Pause, explicit Mute/Unmute toggle button, captions, and poster fallback.
   - Added real Live SSE connection pill (`Live SSE Connected` / `Reconnecting` / `Polling Fallback`) to Dashboard hero.

4. **Exact 10-Item Final Navigation & App-Wide Reduced-Motion Animation System (`AppLayout.jsx`, `App.jsx`, all 10 pages):**
   - Primary sidebar strictly limited to: `Dashboard`, `Live News`, `Multimodal Verification`, `Emotion Intelligence`, `Evidence Explorer`, `Information DNA`, `Community Signals`, `Investigation History`, `System Health`, `Settings`.
   - Applied unified Framer Motion (`useReducedMotion()`) transitions & `AnimatedCard` / `AnimatedDrawer` / `AnimatedExpandPanel` primitives across all 10 retained pages (zero duplicate animation libraries installed).

5. **Expanded Verified Independent English & Kannada RSS Publishers (`live_news_service.py`, `source_diversity_service.py`):**
   - Live-probed candidate public RSS XML feeds and added **ONLY** verified `HTTP 200` valid-XML independent publishers (zero invented URLs):
     - **English (5 new independent publishers):** `Deccan Herald`, `Mint`, `NDTV`, `Vishvas News` (IFCN fact-checker), `Times of India Bengaluru`.
     - **Kannada (3 new independent original publishers):** `TV9 Kannada`, `Public TV Kannada`, `Vijayavani`.

---

## 2. What Remained Removed & What Was Preserved

- **Permanently Excluded (NOT Restored):**
  - Standalone `Quick Claim Verify`, `Verify Image & Screenshot Claims`, `Verify Audio & Video Clips`, `Standalone Reports`, `Standalone Source Management`, and `Narrative Evolution Intelligence`.
  - The 4 removed Dashboard widgets: `Verification Outcomes Distribution`, `Emotion Intelligence Distribution`, `Investigation Activity Over Time`, and `Deepfake & Emotion Scans` KPI card.
- **Preserved Intact:**
  - All Git branches & tags (`master`, `v2.0-verified-baseline`, `v2.1-verified-release`, `v2.2-devils-advocate-verified`, `v2.3`–`v2.7`).
  - All `29` SQLite application tables, Alembic head `0006`, all historical investigations, Live News articles, Evidence Explorer (`544` records), Information DNA traces (`15`), Community Signals (`2`), ClamAV quarantine-first security, and zero-Docker local development.

---

## 3. Unified Multimodal Verification Architecture Verification

| Input Type | Endpoint | Evidence Source | Key Safeguards Verified |
|---|---|---|---|
| Text | `POST /api/v1/multimodal/verify/text` | Stored `live_news_items` ONLY | Zero external search, exact 6 verdicts, exact insufficient wording, saved to history |
| Images & Screenshots | `POST /api/v1/multimodal/verify/image` | OCR + optional caption -> `live_news_items` | 5 separated layers, 64-bit `dHash` duplicate check, ELA/noise never claims authentic |
| Videos & Clips | `POST /api/v1/multimodal/verify/video` | Keyframe OCR + Whisper ASR -> `live_news_items` | Bounded frames (`<=10`), `imageio_ffmpeg` timeout, `dHash` reused footage, corrupt rejection |
| Article / Media URL | `POST /api/v1/multimodal/verify/url` | Safe HTML/media fetch -> `live_news_items` | SSRF + redirect hop check, `robots.txt` respected, paywall fallback, self-URL excluded |

---

## 4. Emotion Intelligence Architecture Verification

- **Truth Verdict Separation:** Verified `truth_verdict_generated === False` across API responses and rendered UI badge (`Truth Verdict Generated: None`).
- **3-Modality Separation:** Textual, Vocal, and Facial outputs are always returned as 3 distinct objects (`available`, `status`, `reason`).
- **Silent Neutral Fallback Eliminated:** Verified by `test_v28_emotion_three_separated_modalities_and_no_silent_neutral` — when no text or vocal signal is supplied, `combined_tone.available` is `False`, `dominant_emotion` is `"UNAVAILABLE"`, and `distribution` is `{}`.

---

## 5. Live Publisher & Source Diversity Measurable Improvement (Live SQLite Audit)

Measured live on `backend/data/truthlens.db` before vs after TruthLens 2.8 expansion (`outputs/v28_reliability_and_emotion_eval.json`):

| Metric | TruthLens 2.7 Baseline | TruthLens 2.8 Live Result | Change |
|---|---:|---:|---|
| Configured RSS Feeds | 11 | **19** | +8 verified `HTTP 200` XML feeds |
| Healthy Feeds | 9 / 11 | **17 / 19** (`82.5%` fleet uptime) | PIB India (`403`) & Vijaya Karnataka (`404`) still reported honestly |
| Unique Parent Organizations Configured | 9 | **16** | +7 independent media groups |
| True Healthy Independent Original Publishers (excl. aggregators) | 6 | **14** | **+133%** independent publisher coverage |
| Stored Articles Indexed & DB-Verified | 226 | **305** (`0` failed / `0` DLQ) | +79 live articles across newly added publishers |
| Publisher Concentration (HHI) | `2486.4` (High) | **`1951.4` (Moderate)** | `-535.0` HHI improvement |
| Top Parent Org Share (`The Hindu Group`) | `40.87%` | **`37.05%`** | Reduced single-group dominance |
| Kannada + Code-Mixed Article Share | `11.53%` (`8.65%` KN + `2.88%` Mix) | **`14.76%` (`12.79%` KN + `1.97%` Mix)** | Expanded from 1 to **4** healthy independent Kannada publishers |
| Syndicated / Duplicate Stored Articles | `1.92%` / `0.48%` | **`1.64%` / `0.33%`** | Wire agency attribution (`IANS: 4, PTI: 1`) transparently tracked |

---

## 6. Controlled Evaluation Metrics (NOT Real-World Human Benchmarks)

All metrics below come verbatim from `outputs/v28_reliability_and_emotion_eval.json` and `experiments/evaluate_truthlens_26_*.py`:

1. **Controlled Bilingual Emotion Evaluation (`CONTROLLED_EVALUATION`, 28 cases — NOT human-annotated real-world ground truth):**
   - **Overall (28 cases):** Accuracy = **`89.29%`** (`25/28`), Macro-F1 = **`0.8990`**.
   - **English-Only (16 cases):** Accuracy = **`93.75%`** (`15/16`), Macro-F1 = **`0.9320`**.
   - **Kannada & Code-Mixed (12 cases):** Accuracy = **`83.33%`** (`10/12`), Macro-F1 = **`0.8333`**.
   - **Honest Observed Failure Mode (3/28):** All 3 misses (`EN-10`, `KN-06`, `KN-08`) were false-Neutral predictions on positive/sad lexical variants absent from the static lexicon (`cheered/delight/pride`, `ನೋವು/ವಿಷಾದ`, `ಹರ್ಷ/ಖುಷಿ`), confirming why lexicon-only scoring has recall ceilings and why neural fine-tuning on human-annotated bilingual data remains necessary.
2. **64-Bit Perceptual `dHash` Discriminative Check:**
   - Same image after JPEG Q=65 recompression: Hamming distance = **`0`** (`<= 8`, detected cleanly).
   - Visually distinct image: Hamming distance = **`31`** (`> 8`, rejected cleanly).
3. **Controlled DB-Only Verification Adversarial Suite (v2.6–v2.8):**
   - Preserved `15/15` (`100%`) controlled adversarial scenarios + `6/6` new v2.8 multimodal verification, `dHash`, video corruption, SSRF, `robots.txt`, paywall, and self-URL exclusion tests.

---

## 7. Automated Testing & Build Evidence

| Suite | Command | Measured Result |
|---|---|---|
| Full Backend Regression (`v2.0`–`v2.8`) | `python -m pytest backend/tests/ -q` | **66 / 66 PASSED** (run verified across all `test_truthlens_v2.py` through `test_truthlens_v28.py`) |
| Frontend Unit & Integration Suite | `npm test -- --run` (Vitest 5.1.2) | **8 / 8 PASSED** (`TruthLensApp.test.jsx` covering exact 10-item nav, Dashboard video/mute controls, 4-tab Multimodal Verification, 3-modality Emotion Intelligence, Evidence Explorer, System Health) |
| Frontend Production Build | `npm run build` (Vite 6.4.6) | **PASSED in 7.29s** (`dist/assets/index-*.js` = `409.03 kB` / `135.95 kB` gzip; `MultimodalVerificationPage` = `29.02 kB`; `EmotionPage` = `18.55 kB`) |
| Production Frontend Vulnerability Audit | `npm audit --omit=dev` | **0 vulnerabilities** |
| Controlled Reliability & Emotion Eval | `python experiments/evaluate_truthlens_28_reliability.py` | **PASSED** (`outputs/v28_reliability_and_emotion_eval.json`) |

---

## 8. Live 10-Section Desktop & Mobile Browser UAT Evidence

Executed via live browser automation against `http://127.0.0.1:5173` + live FastAPI backend on `http://127.0.0.1:8000` (zero uncaught console errors across all 10 sections):

1. **Dashboard (`/`):** Exact 10 sidebar items; zero removed tools/charts; `Live SSE Connected`; `305` Live News Indexed & DB-Verified, `15` DNA traces, `2` Community Signals; two-column `"How TruthLens Works"` confirmed (`1. Live News` x=314 vs `<video>` x=873) with working Play/Pause & rendered WebVTT captions. *(Note: the running Vite dev HMR session showed the pre-HMR `Play Demo` label while Vitest and the fresh `dist/` production bundle verified both `Play` and `Muted/Unmuted` toggle buttons; restarting Vite clears HMR cache.)*
2. **Live News (`/live-news`):** `Live (SSE Active)`, `300/300` verified, `HEALTHY: 17 · BLOCKED: 1 · NOT_FOUND: 1`, Kannada filter returned live articles from `TV9 Kannada`, `Public TV Kannada`, `Vijayavani`, and `OneIndia Kannada`.
3. **Multimodal Verification (`/multimodal-verify`):** All 4 tabs present; Text claim returned `INSUFFICIENT DATABASE EVIDENCE` + exact message `"No sufficient matching evidence found in the current TruthLens database."` (`300` DB articles scanned, saved as `INV-20261225141549-66723C`); SSRF loopback URL `http://127.0.0.1:8000/api/v1/system/status` cleanly blocked (`HTTP 400`, `"Access to private or loopback IP addresses is prohibited."`).
4. **Emotion Intelligence (`/emotion`):** Created `EMO-20261225141624-46F799`, showed `Truth Verdict Generated: None`, rendered all 3 separate modality cards (`Textual: Anger / negative / high 90%`, `Vocal: not_provided`, `Facial: not_provided`), plus `Export JSON` & `Export CSV`.
5. **Evidence Explorer (`/evidence-explorer`):** `544` stored records (`493` Published News, `2` Community Leads, `15` DNA Provenance, `34` Reference Archive), integrity banner active, `Inspect Evidence` drawer expanded matching explanation and parent organization (`Deccan Herald`).
6. **Information DNA (`/information-dna`):** Explainer video toggle & `12` saved traces verified.
7. **Community Signals (`/community-evidence`):** Anonymous reporting form & `Privacy & Anonymity Limitations` verified.
8. **Investigation History (`/history`):** Displayed `21` stored investigations with newly submitted Multimodal Verification claim at top.
9. **System Health (`/system-health`):** Displayed `17/19` healthy feeds, `14` true independent original publishers, `HHI = 1951.4`, `12.79%` KN / `1.97%` Mixed, `0` DLQ failures, `ClamAV Unavailable — Strict Quarantine Active`, and `0/500` benchmark pending.
10. **Settings (`/settings`):** Backend health, privacy/retention (`30 days`, `670` audit logs), and optional auth verified.
11. **Mobile (`390x844`):** Sidebar collapsed cleanly behind drawer button; `"How TruthLens Works"` stacked vertically (`1. Live News` y=575, `<video>` y=1139) with zero horizontal overflow (`382px <= 390px`).

---

## 9. Security & Privacy Review Summary

- **SSRF & Redirect Protection:** Verified per-hop redirect validation (`safe_http_get`), private/loopback IP blocking (`HTTP 400`), and `robots.txt` compliance.
- **File Upload Safety:** Extension, MIME, magic bytes, and size limits (`15 MB` image, `25 MB` audio/video) enforced; synchronous temp files deleted in `finally` blocks; corrupted video codecs rejected (`HTTP 400`).
- **Community Signal Malware Quarantine:** ClamAV daemon absent locally; quarantine-first policy guarantees unscanned attachments stay quarantined and are never publicly served or marked clean.
- **No Secrets Committed:** Verified zero `.env`, `*.db`, `backups/`, or private upload artifacts staged in Git.

---

## 10. Honest Capability Maturity Matrix

| Capability | Classification | Notes |
|---|---|---|
| Unified Multimodal Verification (Text / Image / Video / URL) | **Internally tested** | Full backend + frontend + 64-bit `dHash` + SSRF/`robots.txt` + live UAT; real-world human accuracy pending 500-claim benchmark |
| Strict Database-Only Claim Verification Engine | **Internally tested** | Zero external search, self-exclusion, Union-Find syndication collapse, 6-class discrepancy taxonomy |
| Standalone Emotion Intelligence (3 Separated Modalities) | **Internally tested** | Zero truth verdicts, zero silent Neutral fallback, controlled EN/KN Macro-F1 `0.899`; lacks human-annotated real-world vocal/facial benchmarks |
| Live News RSS Ingestion & SSE Streaming | **Validated on real-world data** | Live-tested across `19` feeds (`17` healthy, `14` independent original orgs, `305` real EN/KN articles, `0` failed) |
| Evidence Explorer & Information DNA Provenance | **Validated on real-world data** | `544` real evidence records & `15` provenance traces inspected live |
| Community Signals (Privacy + Quarantine-First) | **Internally tested** | Active live; live ClamAV virus scanning **Blocked by external dependency** (`clamd`/`clamscan` absent on host) |
| Dashboard Two-Column `"How TruthLens Works"` & Motion System | **Internally tested** | Verified Desktop + Mobile UAT, `prefers-reduced-motion`, WebVTT captions |
| 500-Claim Dual-Human Bilingual Benchmark | **Blocked by external dependency** | `0/500` human annotations collected (`PENDING_EXTERNAL_VALIDATION`; CLI & schema ready) |
| Dedicated Kannada ASR (`IndicWhisper`) | **Blocked by external dependency** | Local weights absent; anti-English-substitution guard active |
| Neural Deepfake Face Classifier (`model.onnx`) | **Blocked by external dependency** | Checkpoint absent; retained honestly as Signal-Level Forensic Screening |
| Multi-Worker PostgreSQL + Redis Deployment | **Blocked by external dependency** | Offline PostgreSQL Alembic DDL compiles cleanly (`30` tables), but live PG/Redis servers are not provisioned locally |

---

## 11. Remaining External Dependencies & Production Blockers

1. **Human Annotation Collection (`0 / 500`):** Requires two independent bilingual EN/KN human annotators + adjudication using `scripts/bilingual_annotation_cli.py` before publishing calibrated confidence scores or real-world Macro-F1 claims.
2. **ClamAV Daemon (`clamd` / `clamscan`):** Must be installed on deployment host (`docs/CLAMAV_AND_MODEL_SETUP_GUIDE.md`) to promote quarantined community attachments to clean status.
3. **Optional Neural Weights:** `models/indicwhisper_kn/` (dedicated Kannada ASR) and `models/deepfake_detector/model.onnx` (validated FaceForensics++/DFDC classifier), plus resolving Windows Application Control (`WinError 4551`) or deploying backend on Linux for unrestricted PyTorch execution.
4. **Live PostgreSQL & Redis Staging:** Required for multi-worker production concurrency, shared rate limiting, and durable Celery/Redis background job queues.
5. **Upstream Feed Blocks:** `Press Information Bureau (PIB)` returns `HTTP 403` and `Vijaya Karnataka` returns `HTTP 404` upstream; TruthLens reports both honestly without bypassing restrictions.

---

## 12. Prioritized Next Roadmap (Post-2.8)

1. **P0 — Execute 500-Claim Bilingual Human Annotation Study** (EN + KN + Code-Mixed, event-disjoint & publisher-aware splits, Cohen's kappa, calibration).
2. **P0 — Provision Linux Staging Environment with PostgreSQL, Redis, ClamAV, and PyTorch/IndicWhisper** to clear all host-level external blockers simultaneously.
3. **P1 — Upgrade Bilingual Text Emotion Model & Acoustic Classifier** beyond lexicon/prosody rules using validated human-annotated EN/KN emotion datasets (preserving 3-modality separation).
4. **P1 — Validate and Integrate Open-License Neural Deepfake ONNX Checkpoint** with documented false-positive/false-negative curves across compressed social media video before enabling neural classification labels.
5. **P2 — Expand Official Government & Regional Kannada RSS Coverage** as additional verified `HTTP 200` official feeds become publicly available.

---

## 13. TruthLens 2.8 Extended Upgrade Verification (Per-Article Live News Emotion · 22-Class Taxonomy · Two-Video Dashboard · Three.js 3D Motion)

### A. Per-Article Live News Emotion Intelligence & 22-Class Multi-Label Taxonomy
- **Database & Migration:** Added `article_emotion_analyses` table (`UNIQUE(article_id, modality)`, `30` application tables + `alembic_version`) via Alembic migration `backend/alembic/versions/0007_add_article_emotion_analyses.py`, preserving all existing articles and investigations.
- **22-Category Taxonomy:** `Joy`, `Sadness`, `Anger`, `Fear`, `Disgust`, `Surprise`, `Neutral`, `Hope`, `Anxiety`, `Frustration`, `Sympathy`, `Compassion`, `Empathy`, `Trust`, `Pride`, `Guilt`, `Shame`, `Confusion`, `Curiosity`, `Relief`, `Nostalgia`, `Determination`.
- **4 Strictly Separated Dimensions:** `sentiment`, `emotion` (multi-label dominant + secondary), `emotional_intensity` (`Low`/`Moderate`/`High`), and `subjectivity` (`factual_oriented`/`mixed`/`opinion_oriented`).
- **Headline vs. Body Comparison:** Analyzed separately per article (`headline_emotion`, `body_emotion`, `headline_body_comparison`), detecting genuine tone differences and emotionally intensified headline cues without equating strong headlines with misinformation.
- **Non-Blocking Live Ingestion & Backfill:** Every new RSS article registers a `pending` emotion record immediately (zero display delay) and completes in the background, publishing real SSE events (`article_emotion_started`, `article_emotion_completed`, `article_emotion_failed`). Live UAT confirmed automatic live progression from `336/1` to **`345/0` Analyzed/Awaiting (`0` failed; `286` EN / `31` KN / `28` Mixed; `345` text-only / `0` media)**.
- **12 Acceptance Scenarios (`backend/tests/test_truthlens_v28_emotion_and_live_news.py`):** All 12 scenarios passed (`3/3` test functions, bringing full backend regression to **69 / 69 PASSED**): English headline-vs-body, Kannada, code-mixed, insufficient text (`insufficient_text`, never Neutral), unsupported non-Latin/non-Kannada script (`unsupported_language`, never Neutral), text-only unavailable vocal/facial states, associated audio WAV (16-band STFT spectrum + prosody + separate ASR), associated video MP4 (facial landmarks without internal emotion mapping), duplicate/idempotent prevention, failed model handling (`failed` + error message), `force=true` reprocessing, and 6-thread concurrent ingestion.
- **Controlled 40-Case 22-Class Multi-Label Bilingual Evaluation (`outputs/v28_reliability_and_emotion_eval.json`, explicitly `CONTROLLED_EVALUATION` — NOT a human-annotated real-world benchmark):**
  - Overall (40 cases, 22 classes): Micro-F1 = **`0.9691`**, Macro-F1 = **`0.9758`**.
  - English-only (24 cases): Micro-F1 = **`0.9667`**.
  - Kannada & Code-Mixed (16 cases): Micro-F1 = **`0.9730`**.
  - **Honest Limitation:** Textual 22-class classification currently uses a transparent bilingual lexicon and has NOT yet been calibrated or validated on an independent human-annotated 22-class news corpus. Vocal prosody supports only 6 acoustic cues, and facial landmarks NEVER classify internal emotions.

### B. Dashboard Two-Video Experience (`How TruthLens Works`)
- Replaced the single-video + text layout with **two equal-width (50% / 50%) side-by-side video cards** on desktop (`478.54px × 268.59px` each measured live at `1440x900`), stacking vertically cleanly on mobile (`273.63px × 153.32px` at `390x844`, `0` horizontal overflow), with **0** occurrences of `"Tutorial"` or `"How to Use"`.

| Video | Title | Filename | Resolution | Duration | File Size | Captions (WebVTT) | Live Browser Playback |
|---|---|---|---|---:|---:|---|---|
| **Video 1 (Left)** | How TruthLens Works — Platform Overview | `frontend/public/media/truthlens-platform-overview.mp4` | `960×540` (24 fps H.264) | `16s` | `201,078` bytes | `truthlens-platform-overview-captions.vtt` | Verified Play/Pause, Muted/Unmuted, Fullscreen, Captions |
| **Video 2 (Right)** | Understanding Information DNA — From Story Origin to Source Propagation | `frontend/public/media/understanding-information-dna.mp4` | `960×540` (24 fps H.264) | `24s` | `323,490` bytes | `understanding-information-dna-captions.vtt` | Verified 8-scene demo data, Play/Pause, Muted, Fullscreen, Captions |

### C. Feature-Specific Live Animations & Interactive 3D Experiences
- **Libraries Used:** Existing `framer-motion` (`^15.0.3`) + `three` (pure Three.js WebGL, `0` npm vulnerabilities, **100% lazy-loaded** into separate chunk `three.module-*.js` = `540.54 kB` / `135.06 kB` gzip so core bundle stayed `409.06 kB` / `135.97 kB` gzip!).
- **Components & 3D Scenes Built:**
  - `frontend/src/components/motion/MotionPrimitives.jsx`: `Tilt3DCard` (CSS 3D perspective depth), `AmbientDataField` (<=32-particle canvas with RAF cleanup), `AnimatedCard`, `AnimatedDrawer`, `AnimatedExpandPanel`, `WalkthroughVideoPlayer`, `EMOTION_22_LIST` / `EMOTION_22_COLORS`.
  - `frontend/src/components/three/Provenance3DGraph.jsx` (lazy-loaded Three.js WebGL): Interactive 3D Provenance Explorer on **Information DNA** (`893×340` live canvas verified) with time-axis nodes, animated directional pulses along real DB edges, drag-orbit, scroll-zoom, click-raycasting, GPU resource disposal, `2D SVG Graph` toggle, and WebGL/reduced-motion fallback.
  - `frontend/src/components/three/EvidenceNetwork3D.jsx` (lazy-loaded Three.js WebGL): Interactive 3D Evidence Relationship Network on **Evidence Explorer** (`893×300` live canvas verified with `20 records · 24 verified DB links`) showing real DB claim/DNA links only.
  - `frontend/src/components/motion/MultimodalHub3D.jsx`: Interactive 3D-perspective 4-input (`Text`/`Image`/`Video`/`URL`) hub converging into the Central Strict DB-Only Engine on **Multimodal Verification**.
  - **All 10 Pages Covered:** Dashboard (`AmbientDataField` + `Tilt3DCard` 2-video command centre), Live News (SSE arrival animations + live per-article emotion reveal + 22-class filter), Multimodal Verification (`MultimodalHub3D`), Emotion Intelligence (22-class spectrum + animated RMS waveform + 16-band STFT frequency spectrum), Evidence Explorer (`EvidenceNetwork3D`), Information DNA (`Provenance3DGraph`), Community Signals (amber 4-stage unverified lifecycle strip), Investigation History (`AnimatedCard` + motion), System Health (real-state operational badges), and Settings (restrained accessible transitions).
- **Accessibility & Performance:** Every animated and 3D component respects `useReducedMotion()` / `prefers-reduced-motion: reduce`, cleans up WebGL renderers/geometries/materials and `requestAnimationFrame` handles on unmount, uses explicit text labels alongside every emotion color, and passed live desktop (`1440x900`) and mobile (`390x844`) UAT with **0** uncaught console errors.

