# TruthLens 2.1 — Live Evidence & Live News Integration Report

**Date:** 2026-12-23  
**Service:** `backend/app/services/live_news_service.py`  
**Endpoints:** `GET /api/v1/news`, `POST /api/v1/news/refresh`, `GET /api/v1/news/status`, `GET /api/v1/news/{news_id}`, `POST /api/v1/news/{news_id}/investigate`  
**Artifact Reference:** `outputs/v21_real_validation.json`

---

## 1. Modular Provider Architecture

TruthLens 2.1 replaces local-only static evidence lookups with a modular, SSRF-safe provider abstraction (`LiveNewsService`) supporting independent enablement, per-provider error handling, rate-limit safety, real article URLs, genuine news thumbnails, publication/retrieval timestamps, and relational SQLite/PostgreSQL caching (`live_news_items`).

| Provider ID | Publisher / Source | Language | Category | Source Tier | Live Test Result (`2026-12-23`) |
|---|---|---|---|---|---|
| `the_hindu_national` | The Hindu | EN | National | Wire & Journalism | **HTTP 200 OK** (4–6 items ingested) |
| `indian_express` | The Indian Express | EN | National | Wire & Journalism | **HTTP 200 OK** (4–6 items ingested) |
| `bbc_india` | BBC News India | EN | International | Wire & Journalism | **HTTP 200 OK** (4–6 items ingested) |
| `the_hindu_tech` | The Hindu Technology | EN | Technology | Wire & Journalism | **HTTP 200 OK** (4–6 items ingested) |
| `the_hindu_business` | The Hindu Business | EN | Business | Wire & Journalism | **HTTP 200 OK** (4–6 items ingested) |
| `altnews_fc` | Alt News | EN | Fact-Check | Independent IFCN | **HTTP 200 OK** (4–6 items ingested) |
| `factly_fc` | Factly | EN | Fact-Check | Independent IFCN | **HTTP 200 OK** (4–6 items ingested) |
| `oneindia_kn` | OneIndia Kannada | KN | Regional | Wire & Journalism | **HTTP 200 OK** (4–6 items ingested) |
| `google_news_kn` | Google News Kannada | KN | Regional | Wire & Journalism | **HTTP 200 OK** (run 1: 4 items) / **HTTP 429** (run 2 rate-limited, handled gracefully) |
| `pib_india` | Press Information Bureau (PIB) | EN | Government | Official Government | **HTTP 403** (WAF blocked automated RSS fetch; logged honestly as `error`, zero fabricated items) |
| `vijayakarnataka_kn` | Vijaya Karnataka | KN | Regional | Wire & Journalism | **HTTP 404** (feed URL changed; logged honestly as `error`) |
| `newsapi` (Optional) | NewsAPI.org | EN | Multi | Wire & Journalism | `unconfigured` (`NEWS_API_KEY` not set — returns honest configuration guide) |
| `google_factcheck` (Optional) | Google Fact Check Tools API | EN/KN | Fact-Check | Independent IFCN | `unconfigured` (`GOOGLE_FACTCHECK_API_KEY` not set — returns honest configuration guide) |

---

## 2. Live Verification Results

- **Validation Run 1 (`experiments/validate_real_models_and_multimodal.py`):** `9 / 11` RSS providers succeeded (`36` real live articles persisted).
- **Live Server Refresh (`POST /api/v1/news/refresh`):** `8 / 11` RSS providers succeeded (`48` real live articles persisted; `51` total unique items indexed in `live_news_items` after deduplication by SHA-256 URL hash).
- **Real News Imagery Verification (Browser E2E UAT):** `18` article thumbnails rendered cleanly in `/live-news` at `337.5×168` with **0 broken images (`naturalWidth === 0`)**; articles without RSS media tags rendered clean branded gradient fallbacks with publisher badges.
- **Freshness Transparency:** Every stored record separates `published_at` (from RSS `<pubDate>`) and `retrieved_at` (UTC ingestion timestamp). Items older than 2 hours are labeled `cached_historical` and NEVER presented as live.

---

## 3. Evidence Engine Integration & Honest Unavailability

- `VerificationService.verify_text(...)` queries `live_news_service.search_external_evidence(claim_text, limit=6)` alongside the 34-record verified local corpus.
- Retrieved external passages pass through the same `EvidenceRankingService` relevance gate (substantive token/entity overlap + temporal check + source lineage deduplication) before entering stance evaluation and sufficiency arbitration.
- When no external API key is configured and no cached/live RSS passage matches, `provenance.external_search_status` explicitly reports `"external_search_unavailable"` (or `"cached_rss_evidence_included"` when cached RSS passages participated). TruthLens never substitutes fabricated external evidence.

---

## 4. Defect Found & Fixed During UAT

- **Finding:** During browser UAT on `/live-news`, filtering by `ಕನ್ನಡ (Kannada)` returned `0` cards because OneIndia Kannada headlines containing Latin acronyms (`TV9`, `BJP`, URLs) were detected as `mixed` rather than `kn`.
- **Fix Applied:** Updated `live_news_service.py` so Kannada-provider feeds with Kannada script (`kn` or `mixed`) normalize cleanly to `kn`, and `list_news(language="kn")` matches `language IN ('kn', 'mixed')`.

---

## 5. Status Assessment

- **Public RSS Live News & Evidence Ingestion (EN + KN):** `Implemented and tested`
- **Optional NewsAPI & Google Fact Check Tools API Connectors:** `Blocked by environment or missing API credentials` (full provider code & configuration UI implemented; requires user-supplied `NEWS_API_KEY` / `GOOGLE_FACTCHECK_API_KEY` in `backend/.env`)
