# TruthLens 2.5 — Automatic Live News & Real-Time Updates Architecture (Parts 2 & 3)

**Date:** 2026-12-25  
**Modules:** `live_news_service.py`, `live_ingestion_scheduler.py`, `live_event_bus.py`, `sources.py`, `live_events.py`, `useLiveNewsStream.js`, `LiveNewsPage.jsx`, `SourceManagementPage.jsx`

---

## 1. Unified Single-Pipeline Architecture

TruthLens 2.5 eliminates manual-refresh-only news by unifying managed feed ingestion, continuous database-only verification, delayed Community Signal matching, and real-time browser streaming inside a single architecture:

```mermaid
flowchart LR
  SRC["Managed news_sources Registry (7 Health States)"] --> SCHED["LiveIngestionScheduler (Lifespan Worker + Restart Recovery)"]
  SCHED --> FETCH["Conditional HTTP Fetch (ETag/Last-Modified + 429/5xx Backoff)"]
  FETCH --> STORE["live_news_items + live_article_processing (Content-Hash Dedup)"]
  STORE --> DBV["Strict DB-Only Claim Verification (6 Verdicts)"]
  STORE --> CM["Delayed Community Signal Matching"]
  DBV --> BUS["LiveEventBus (live_events table + SSE Fanout)"]
  CM --> BUS
  BUS --> UI["useLiveNewsStream.js (SSE + Bounded Fallback Poll -> LiveNewsPage)"]
```

---

## 2. Source Health States & Conditional Polling

Every managed source in `news_sources` tracks exact health states (`HEALTHY`, `DEGRADED`, `RATE_LIMITED`, `BLOCKED`, `NOT_FOUND`, `UNREACHABLE`, `DISABLED`), poll interval (`60..86400s`), `last_attempted_at`, `last_succeeded_at`, `articles_retrieved_total`, `consecutive_failures`, `etag`, `last_modified`, and append-only `source_health_history`.
- Conditional `If-None-Match` / `If-Modified-Since` headers prevent redundant downloads (`HTTP 304 Not Modified`).
- SHA-256 `content_hash` skips unchanged articles (`unchanged`) while legitimately updated articles emit `article_updated` and re-run verification.
- Never invents unverified RSS URLs or bypasses upstream `403`/`404` blocks.

---

## 3. Real-Time Browser Updates Without Refresh

- **Primary Transport:** `GET /api/v1/live/events` (`text/event-stream`) with `Last-Event-ID` replay, 15s keepalive heartbeats, and privacy scoping (reviewer-only community events never stream to unauthenticated clients).
- **Fallback & Resilience (`useLiveNewsStream.js`):** Deduplicates events by `ev.id`, reconnects with exponential backoff, switches to bounded fallback polling (`GET /api/v1/live/events/recent?after_seq=...`) during SSE outages, and displays `Live (SSE Active)` ONLY when `EventSource` is open (`Reconnecting` / `Offline` otherwise).
- **Measured Event Latency (`outputs/v25_live_and_community_eval.json`):** `p50 = 7.62 ms`, `p95 = 10.19 ms`.
