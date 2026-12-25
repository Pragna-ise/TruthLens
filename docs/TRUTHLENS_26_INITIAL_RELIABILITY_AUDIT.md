# TruthLens 2.6 — Initial Reliability Audit

**Audit Date (UTC):** 2026-12-25  
**Base Branch Verified:** `feature/truthlens-2.5-live-community-intelligence`  
**Base Commit Verified:** `d811053b2f0f4a491311451cec8d51c64eedd155`  
**Target Branch Created:** `feature/truthlens-2.6-evidence-reliability`  
**Verified SQLite Backup:** `backups/truthlens_sqlite_20261225T122413Z.db` (`10,465,280` bytes; `PRAGMA integrity_check = ok`)  
**Audited Database Snapshot:** `backend/data/truthlens.db` (`29` application tables + `sqlite_sequence`, `193` `live_news_items`, `11` `news_sources`, `1` `community_reports`)

---

## 1. Executive Summary

This audit independently inspected the TruthLens 2.5 codebase, database state, Alembic migrations, API routes, frontend pages, and test suite without trusting previous release reports.

TruthLens 2.5 delivers a genuinely working local full-stack application (all 50 backend tests and 9 frontend Vitest tests pass, live SSE updates work, strict database-only verification runs without external web search, and Narrative Evolution Intelligence was cleanly retired). However, applying a strict **real-world reliability** lens exposes critical engineering, AI validation, security, and source-diversity gaps that TruthLens 2.6 must address directly and document honestly.

---

## 2. Feature Classification Matrix

| # | Feature / Subsystem | Classification | Inspected Source & Runtime Evidence | Key Reliability Gaps Found |
|---|---|---|---|---|
| 1 | **Live News RSS Ingestion & Scheduler** | **Implemented and verified** (with upstream feed gaps) | `live_news_service.py`, `live_ingestion_scheduler.py`, `news_sources` (`11` rows), `live_news_items` (`193` rows) | 9/11 feeds `HEALTHY`, 1 `BLOCKED` (PIB HTTP 403), 1 `NOT_FOUND` (Vijaya Karnataka HTTP 404). `alembic_version` table not stamped on live SQLite DB (created via `database.py` DDL). |
| 2 | **Server-Sent Events (SSE) Live Updates** | **Implemented and verified** | `live_event_bus.py`, `live_events.py`, `useLiveNewsStream.js` | Single-process in-memory pub/sub + SQLite `live_events` replay; no Redis pub/sub multi-worker fan-out tested. |
| 3 | **Strict Database-Only Claim Verification** | **Implemented but insufficiently tested** | `db_only_verification_service.py` (419 lines) | Lacks explicit 6-class discrepancy taxonomy (cannot distinguish `updated_report`, `different_measurement_method`, `minor_numerical_discrepancy`, `incomplete_context_apparent_contradiction` from `genuine_contradiction`); lacks structured subject/predicate/object/attribution/uncertainty claim objects in response; lacks full traceable `relevant_excerpt` + `matched_claim` per evidence item; lacks adversarial 15-scenario evaluation. |
| 4 | **Information DNA Story Origin Tracing** | **Implemented and verified** | `information_dna_service.py` (918 lines), `article_provenance_utils.py` (708 lines), `dna.py` | Pair dependency explanations exist across 8 classes, but need tighter integration into DB-only verification (`independent_reporting_paths_count`, shared-wire / repeated-false-claim guard) and clearer pair-level evidence trails. |
| 5 | **Community Signal (Anonymous Reporting & Matching)** | **Implemented but insufficiently tested** | `community_signal_service.py` (945 lines), `community.py` | Missing duplicate-report detection & spam burst protection; missing quarantine-until-scanned workflow and ClamAV integration (Mandatory Requirement B); missing 11-scenario adversarial community evaluation. |
| 6 | **Malware Scanning & Attachment Quarantine (ClamAV)** | **Missing / Blocked locally** | `community_signal_service.py` lines 150–237 | Only validates extension, MIME, magic bytes, size, and EXIF stripping. No `quarantine/` staging, no `clamd`/`clamscan` integration, no EICAR handling, no `quarantined_scanner_unavailable` policy. Local Windows host has neither `clamscan` nor `clamd` installed. |
| 7 | **Publisher & Source Diversity Analytics** | **Missing** | `news_sources` (`11` rows), `live_news_items` (`193` rows) | Actual DB inspection reveals **The Hindu Group accounts for 80/193 articles (41.5%)** across 3 feeds (`The Hindu`, `The Hindu Technology`, `The Hindu Business`); `Google News Kannada` (26 articles) is an aggregator, not an original publisher; Kannada accounts for only `17` `kn` + `6` `mixed` articles (`11.9%`) vs `170` `en` (`88.1%`). No diversity metrics API or UI exists yet (Mandatory Requirement C). |
| 8 | **Bilingual AI & 500-Claim Human Benchmark** | **Blocked by missing external dataset & model weights** | `data/benchmarks/bilingual_500_annotation_template.csv` (2 placeholder rows), `audio_analysis_service.py` | **0 / 500** dual-human-annotated claims exist (schema lacks `annotator_1_id`, `annotator_2_id`, `split`, `publisher_group`, Cohen's kappa validator). Whisper `base` runs locally, but IndicWhisper Kannada weights are absent (`indic_whisper_configured: False`). |
| 9 | **Deepfake & Visual Forensics** | **Partially implemented (Forensic Screening only)** | `deepfake_service.py` | Genuine OpenCV YuNet ONNX + ELA + noise + EXIF + temporal jitter. Neural classifier `models/deepfake_detector/model.onnx` is absent (`pending_trained_checkpoint`). Correctly labeled Signal-Level Forensic Screening. |
| 10 | **Multimodal Emotion Intelligence** | **Implemented but insufficiently validated** | `emotion_service.py` | Separates textual, vocal prosody (`librosa`), and facial expression estimates with non-psychological disclaimers, but lacks independent human-labelled EN/KN validation. |
| 11 | **Authentication, Privacy & Security Controls** | **Implemented and verified** (single-node) | `auth.py`, `security.py`, `privacy.py` | JWT auth, password hashing, SSRF checks, rate limiting, and audit logs pass tests. Needs dedicated anonymous Community submission rate-limiting, malware quarantine enforcement, and full v2.6 security review. |
| 12 | **PostgreSQL & Redis Multi-Worker Production** | **Blocked by external infrastructure** | `alembic/` (revisions `0001`–`0005`), `database.py` | Local SQLite works cleanly; no external PostgreSQL or Redis server is provisioned on this Windows host. Optional non-Docker production configuration & Celery worker scaffold are needed while preserving SQLite local dev. |

---

## 3. Concrete Findings Driving TruthLens 2.6 Implementation

1. **Discrepancy Conflation Risk in `db_only_verification_service.py`:** Currently any numeric difference `>3%` without differing reporting period defaults to `contradicts` — conflating updated reports, different measurement methods (e.g., confirmed vs estimated / provisional), minor rounding discrepancies (`<=5%`), and missing context with genuine contradictions.
2. **Repeated False Claim / Syndication Amplification Risk:** When two outlets repeat identical/near-identical phrasing or share a wire/press release, the verifier must strictly count them as **1 source path** (never independent corroboration) and display `independent_reporting_paths_count`.
3. **Attachment Security Gap (Mandatory Requirement B):** `community_attachments` currently writes directly to `restricted_originals` and `redacted_previews` with `scan_status = validated_and_exif_stripped`, without passing through quarantine or a ClamAV scanner abstraction. In TruthLens 2.6, every upload will be staged in `uploads/community/quarantine/`, scanned via optional ClamAV (`clamd`/`clamscan`), rejected immediately on malware/EICAR detection, and held in `quarantined_scanner_unavailable` (never silently marked clean!) when ClamAV is unavailable.
4. **Severe Publisher & Language Imbalance Revealed by Live DB (Mandatory Requirement C):**
   - `11` configured feeds represent only `9` unique feed names and only `7` unique healthy parent organizations (since The Hindu operates 3 feeds, PIB is HTTP 403, Vijaya Karnataka is HTTP 404, and Google News Kannada is an aggregator).
   - `88.1%` of stored articles are English (`170/193`), `8.8%` Kannada (`17/193`), `3.1%` code-mixed (`6/193`).
5. **Alembic Stamp Drift on Live SQLite File:** `backend/data/truthlens.db` had all 29 tables created via `database.py` without an `alembic_version` row. TruthLens 2.6 will add non-destructive Alembic revision `0006_v26_malware_scan_and_reliability` (additive columns only on `community_attachments` and `community_reports`, preserving all 29 tables and 100% of stored records) and verify both fresh `0001 -> 0006 -> 0005 -> 0006` and live DB compatibility.
6. **Zero Human-Annotated Benchmark Rows (Mandatory Requirement A):** `data/benchmarks/bilingual_500_annotation_template.csv` contains 2 blank template placeholders (`0 / 500` real human annotations). TruthLens 2.6 will build the full dual-annotator schema, adjudication workflow, Cohen's kappa agreement calculator, and event-disjoint/publisher-aware split validator while keeping the honest `PENDING EXTERNAL VALIDATION (0 / 500)` status.

---

## 4. Planned TruthLens 2.6 Remediation Roadmap

1. Upgrade `db_only_verification_service.py` with structured claim extraction (SPO, attribution, uncertainty, period, quantity, location), 6-class discrepancy taxonomy, full traceable `relevant_excerpt` + `matched_claim` per evidence item, Information DNA independent reporting path counts, and `POST /api/v1/news/{news_id}/save-investigation`.
2. Build `experiments/evaluate_truthlens_26_verification.py` covering all **15 adversarial scenarios** with event-disjoint & publisher-aware metrics.
3. Build `backend/app/services/malware_scanner_service.py` (optional ClamAV `clamd`/`clamscan` + EICAR detection + strict quarantine policy), Alembic `0006`, duplicate/spam community report defense, and `experiments/evaluate_truthlens_26_community.py` (11 adversarial scenarios).
4. Upgrade bilingual benchmark schema + `experiments/evaluate_truthlens_26_bilingual_benchmark.py` (Cohen's kappa, split leakage checks, separate EN/KN/code-mixed diagnostics, honest `0 / 500` count) and verify Kannada ASR honesty.
5. Build `backend/app/services/source_diversity_service.py` + `GET /api/v1/sources/diversity` + frontend **Source Diversity Dashboard**.
6. Enhance Live News Verification Drawer, Community Reviewer Quarantine UI, optional PostgreSQL/Redis production config templates, comprehensive pytest + Vitest + live browser UAT, and produce all 10 TruthLens 2.6 reports.
