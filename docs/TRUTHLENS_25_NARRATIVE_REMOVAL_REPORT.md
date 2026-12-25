# TruthLens 2.5 — Safe Narrative Evolution Removal Report (Part 1)

**Date:** 2026-12-25  
**Branch:** `feature/truthlens-2.5-live-community-intelligence`  
**Pre-Removal Verified DB Backup:** `backups/truthlens_sqlite_20261225T094231Z.db` (`7,954,432` bytes, `PRAGMA integrity_check=ok`)

---

## 1. Standalone Narrative Evolution Components Removed

| Component | Path Removed / Cleaned | Rationale |
|---|---|---|
| Standalone Narrative Service | `backend/app/services/narrative_intelligence_service.py` (deleted) | Retired as standalone product feature; reusable provenance/claim/quantity utilities migrated cleanly first. |
| Standalone Narrative REST Router | `backend/app/api/v1/endpoints/narratives.py` (deleted) & deregistered from `backend/app/api/v1/router.py` | Removed `/api/v1/narratives/*` endpoints cleanly with zero dangling imports. |
| Narrative-to-DNA Bridge | `POST /api/v1/dna/from-narrative/{narrative_id}` removed from `dna.py` & `information_dna_service.py` | Replaced by direct Live News DB provenance bridge: `POST /api/v1/dna/from-news/{news_id}`. |
| Narrative Frontend Dashboard | `frontend/src/pages/NarrativeIntelligencePage.jsx` (deleted); `/narrative-intelligence` route, nav link, and `api.js` helpers removed | Eliminated dead route, navigation item, and JS bundle chunk. |
| Narrative-Specific Evaluation | `experiments/evaluate_truthlens_24_narrative_and_dna.py` (deleted); replaced by `experiments/evaluate_truthlens_25_live_and_community.py` | Removed standalone narrative benchmark while keeping Information DNA evaluation active. |
| Narrative-Specific Tests | Standalone `/api/v1/narratives/*` tests retired from `test_truthlens_v24.py` | Kept all B1/B7/B10, Verdict Stability, Information DNA, and Alembic `0004` regression tests intact! |

---

## 2. Preserved Shared Functionality & Zero-Data-Loss Guarantee

1. **Shared Provenance Utilities Migrated to `backend/app/services/article_provenance_utils.py`:**
   - `ingest_article_inputs`, `extract_structured_claims`, `parse_quantity`, `extract_reporting_period`, `detect_agency`, `extract_quotes`, `extract_citations_and_docs`, `shingles`, `jaccard`, `canonical_url`, `parse_iso_dt`, `article_canonical_entities`, `persist_dna_trace`, `load_dna_trace`, `list_dna_traces`.
   - Now reused cleanly by **Information DNA**, **Strict Database-Only Verification**, **Live News Continuous Processing**, and **Community Signal**.
2. **Database Tables & User Data Preserved:**
   - **Zero destructive `DROP TABLE` statements executed.** Existing `narrative_investigations` (storing `mode='information_dna'` traces and prior historical records), `narrative_articles`, `narrative_claims`, `narrative_relationships`, and `narrative_timeline_events` remain completely intact with zero user data loss.
3. **Retained Core Engines:**
   - Information DNA (`/api/v1/dna/*`), Evidence Intelligence Engine (`/api/v1/verify/*`), Verdict Stability Explorer (`/api/v1/investigations/{id}/stability`), Investigation History, Auth & Privacy controls, Signal-Level Forensic Screening, and Multimodal Emotion Intelligence remain intact.
