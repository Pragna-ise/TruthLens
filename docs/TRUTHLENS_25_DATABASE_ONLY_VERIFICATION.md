# TruthLens 2.5 — Strict Database-Only Claim Verification Report (Part 4)

**Date:** 2026-12-25  
**Module:** `backend/app/services/db_only_verification_service.py`  
**Endpoints:** `GET /api/v1/news/{news_id}/verification`, `POST /api/v1/news/{news_id}/verify-db`

---

## 1. Strict Isolation & Integrity Guarantees

1. **Zero External Calls:** `external_search_invoked = False` permanently. Never queries Google Search, Google Fact Check API, Wikipedia, or external web pages.
2. **Circular Evidence Prevention:**
   - Strictly excludes `article_id == current_article_id` (`self_article_excluded = True`).
   - Filters out exact canonical URL duplicates and near-verbatim copies (`shingle Jaccard >= 0.85`).
   - Uses `information_dna_service.classify_pair_dependency()` so syndicated wire copies (`explicit_news_agency_attribution`, `likely_syndication`, `directly_cited_source`) are never double-counted as independent corroboration.
   - Strictly excludes unverified anonymous community reports (`community_reports_used_as_news_evidence = False`).
3. **Non-Location Topic Alignment Guard:** Prevents unrelated stories in the same city (e.g., Bengaluru water pipeline burst vs. Bengaluru Metro signaling) from triggering false numerical contradictions on shared city entities.
4. **Exact 6 Database-Only Verdict Categories:**
   - `SUPPORTED BY DATABASE REPORTS`
   - `CONTRADICTED BY DATABASE REPORTS`
   - `MIXED DATABASE EVIDENCE`
   - `INSUFFICIENT DATABASE EVIDENCE` — always displays exact message: *"No sufficient matching evidence found in the current TruthLens database."*
   - `OPINION / NOT OBJECTIVELY VERIFIABLE`
   - `OUTDATED OR MISSING CONTEXT`
5. **Mandatory Coverage Disclaimer:** Clearly informs users that absence of matching database articles does NOT mean a claim is false and that TruthLens did not search the entire internet.

---

## 2. Controlled Evaluation Results (`outputs/v25_live_and_community_eval.json`)

- **Scope:** Controlled synthetic fixtures only (independent real-world newsroom accuracy is `PENDING EXTERNAL VALIDATION`).
- **English (EN):** `4 / 4 (1.00)` across `SUPPORTED`, `CONTRADICTED`, `OUTDATED OR MISSING CONTEXT` (FY period shift), and `INSUFFICIENT` (PTI wire syndication non-double-counting).
- **Kannada (KN):** `2 / 2 (1.00)` across cross-lingual `SUPPORTED` (`ಕೇಂದ್ರ ಬಜೆಟ್ 2024 ... 11.11 ಲಕ್ಷ ಕೋಟಿ`) and `INSUFFICIENT` (unseen claim).
- **False Contradiction Rate:** **`0.00`**.
- **Processing Latency:** `p50 = 37.06 ms`, `p95 = 60.72 ms`.
