# TruthLens 2.3 — Live News, RSS & Broadcast Pipeline Audit

**Date:** 2026-12-23 · **Branch:** `feature/truthlens-2.3-reliability`  
**Service & UI:** `backend/app/services/live_news_service.py`, `backend/app/api/v1/endpoints/news.py`, `frontend/src/pages/LiveNewsPage.jsx`

---

## 1. Strict Distinction Between RSS Articles and Live TV Broadcasts

- **What IS Implemented:** Public HTTP(S) RSS/Atom news & IFCN fact-check article ingestion (`11` configured feeds across English & Kannada), stored in `live_news_items` with real article URLs, genuine RSS thumbnails (plus branded fallbacks), `published_at`, `retrieved_at`, headline deduplication, and explicit freshness labeling (`recent_retrieved` ≤ 2 hours vs `cached_historical` > 2 hours).
- **What Is NOT Implemented:** Live television broadcast monitoring (HLS/SRT/RTMP/SDI streams). UI explicitly displays `"RSS Article Ingestion Feed · Not a Live TV Broadcast Stream"`.
- **Separate Licensed Architecture:** Documented in `docs/AUTHORISED_BROADCAST_MONITORING_ARCHITECTURE.md` (no DRM or access-control bypass).

---

## 2. Live Provider Health Audit

| Provider | Language | Category | Observed Live HTTP Status | Deduplication & Attribution |
|---|---|---|---|---|
| The Hindu (National, Tech, Business — 3 feeds) | EN | Politics, Tech, Business | **200 OK** | URL SHA-256 + headline fingerprint dedup |
| The Indian Express | EN | Politics | **200 OK** (plus live full-article extraction verified in UAT) | Full publisher & canonical URL preserved |
| BBC News India | EN | International | **200 OK** | Preserved |
| Alt News | EN | Fact-Check | **200 OK** | IFCN attribution preserved |
| Factly | EN | Fact-Check | **200 OK** | IFCN attribution preserved |
| OneIndia Kannada | KN | Regional | **200 OK** (`6` cards verified under `KN` filter) | Normalized `kn`/`mixed` filter verified |
| Google News Kannada | KN | Regional | **200 OK** / intermittent **429** rate-limit | Handled gracefully without failing other feeds |
| PIB India | EN | Government | **403 Forbidden** (upstream WAF) | Logged honestly as `error`; zero bypassed or fabricated items |
| Vijaya Karnataka | KN | Regional | **404 Not Found** (upstream URL changed) | Logged honestly as `error`; candidate for replacement with working Kannada RSS feed |

---

## 3. Verified Improvements & Remaining Work

- **Verified:** Syndicated headline deduplication (`seen_headline_sigs`), Kannada language filter (`language IN ('kn', 'mixed')`), live full-article body extraction on `news_item` unified investigations, `0` broken thumbnail images in browser UAT, and RSS health exposure inside `GET /api/v1/system/metrics`.
- **Remaining:** Replace dead `vijayakarnataka_kn` URL with a verified secondary Kannada publisher RSS feed (e.g., Prajavani/Udayavani if public RSS permitted) and implement licensed streaming ingestion only when authorized broadcaster feeds are available.
