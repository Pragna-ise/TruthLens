# TruthLens 2.5 — Initial Repository Audit & Removal Plan

**Date:** 2026-12-25  
**Baseline Audited:** `feature/truthlens-2.4-narrative-intelligence` (commit `adba86d3981d5aaa0d5055bc13ada23df4929323`)  
**Verified Pre-v2.5 Backup:** `backups/truthlens_sqlite_20261225T094231Z.db` (`7,954,432` bytes, `PRAGMA integrity_check=ok`)  
**Active Feature Branch:** `feature/truthlens-2.5-live-community-intelligence`

---

## 1. Current Repository State (Directly Inspected)

1. **Live News Ingestion (`backend/app/services/live_news_service.py`, `backend/app/api/v1/endpoints/news.py`):**
   - Currently strictly **manual pull-only** via `POST /api/v1/news/refresh` (`PUBLIC_RSS_PROVIDERS` hardcoded in Python memory — 11 EN/KN RSS feeds).
   - No background polling scheduler, no DB-persisted source registry (`news_sources`), no source enable/disable or interval management, no per-source health history, no automatic post-ingestion claim verification, and no automatic restart recovery for unprocessed articles.
2. **Real-Time Frontend Updates (`frontend/src/pages/LiveNewsPage.jsx`):**
   - Strictly manual: `loadNews()` runs only on initial mount, filter change, or manual click of **Refresh Live Feeds**.
   - Zero SSE (`EventSource`) or WebSocket subscription; zero live connection status (`Live` / `Reconnecting` / `Offline`); zero automatic card/verification updates without manual refresh.
3. **Claim Verification (`backend/app/services/verification_service.py`):**
   - `verify_text()` currently combines local static ground-truth corpus + Google Fact Check API + ingested RSS + **live Wikimedia REST API**.
   - There is **no dedicated strict database-only verification path** that compares newly ingested news articles exclusively against other eligible stored articles in `live_news_items` while excluding the article itself, duplicates, syndicated wire copies, and unverified anonymous reports.
4. **Narrative Evolution Intelligence vs. Information DNA Dependency Audit:**
   - `information_dna_service.py` directly imports `_parse_iso_dt`, `_canonical_url`, `_jaccard`, `_shingles`, `_substantive_tokens`, and `NarrativeIntelligenceService` from `narrative_intelligence_service.py`.
   - `dna.py` directly imports `ArticleInput`, `AddNarrativeArticlesRequest` from `narratives.py` and exposes `POST /api/v1/dna/from-narrative/{narrative_id}`.
   - `frontend/src/App.jsx`, `AppLayout.jsx`, `api.js`, `NarrativeIntelligencePage.jsx`, and `TruthLensApp.test.jsx` reference `/narrative-intelligence`.
   - Shared database tables (`narrative_investigations`, `narrative_events`, `narrative_articles`, `narrative_claims`, `narrative_relationships`, `narrative_timeline_events`) hold persisted Information DNA records (`mode='information_dna'`) and historical rows — **MUST BE PRESERVED intact (zero destructive table drops)**.
5. **Community Signal (Anonymous Event Reporting & Delayed News Matching):**
   - Not implemented yet. Requires privacy-segregated schema (`community_reports`, `community_report_private_meta`, `community_attachments`, `community_report_reviews`, `community_news_matches`), EXIF/GPS-stripping media intake, abuse/doxxing flags, reviewer authorization, and bidirectional delayed news matching.

---

## 2. Controlled Removal & Migration Plan (Phase 2)

- **Extract shared utilities** into `backend/app/services/article_provenance_utils.py` (article ingestion, agency detection, quote/citation extraction, numerical/unit/period parsing, shingling, Jaccard, canonical URL, structured claims, shared persistence).
- **Safely delete standalone Narrative Evolution files:**
  - `backend/app/api/v1/endpoints/narratives.py`
  - `backend/app/services/narrative_intelligence_service.py`
  - `frontend/src/pages/NarrativeIntelligencePage.jsx`
  - `experiments/evaluate_truthlens_24_narrative_and_dna.py`
- **Preserve:** All shared DB tables (`narrative_*`), `information_dna_service.py` (upgraded to connect directly to `live_news_items`), `verification_service.py` + Verdict Stability Explorer, all existing investigations & user accounts.
