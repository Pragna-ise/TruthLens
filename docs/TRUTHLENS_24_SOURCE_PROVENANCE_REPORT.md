# TruthLens 2.4 — Source Provenance & Syndication Analysis Report

**Date:** 2026-12-25  
**Modules:** `narrative_intelligence_service.py`, `information_dna_service.py`, `source_validation_service.py`, `live_news_service.py`

---

## 1. Provenance Integrity Principles Enforced

1. **Syndication Is Never Counted as Independent Corroboration:**
   - Explicit wire tags (`PTI`, `ANI`, `Reuters`, `AFP`, `AP`, `IANS`, `UNI`, `PIB`, plus Kannada wire cues `ಪಿಟಿಐ`, `ಎಎನ್‌ಐ`, `ಪಿಐಬಿ`) are extracted during ingestion.
   - High 4-gram shingle Jaccard similarity (`>= 0.35`) triggers `likely_syndication` even when wire tags are stripped.
   - Both Narrative Evolution Intelligence and Information DNA count `independent_reporting_articles` / `identifiable_original_sources` separately from `distinct_publishers` and emit an explicit **`amplification_warning`** when multiple publishers amplify a single underlying wire/release.
2. **Primary Document Lineage:**
   - Official orders, notifications, circulars, gazettes, budget documents, PIB press releases, RBI bulletins, and Supreme Court orders are tracked as first-class `primary_document` graph nodes (`shared_primary_document` edges).
3. **Timestamp Honesty:**
   - Distinguishes `original_published`, `last_updated`, and `retrieval_time` (`timestamp_provenance: retrieval_only`).
   - Missing publication dates are NEVER invented and NEVER ordered by API/search input position.
4. **RSS News Feed Provenance & Health (Part B7):**
   - `live_news_service.py` adds bounded exponential backoff (up to 3 attempts on `429`/`502`/`503`/`504`) and classifies upstream statuses honestly (`healthy`, `degraded_rate_limited`, `blocked_upstream_403` e.g. PIB India, `not_found_upstream_404` e.g. Vijaya Karnataka legacy RSS URL, `unreachable`) without fabricating alternative unverified endpoints.
   - Cached RSS items older than 2 hours remain labeled `cached_historical` and are never misrepresented as live television broadcasts.
