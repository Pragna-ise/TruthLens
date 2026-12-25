# TruthLens 2.5 — Community Signal Architecture (Parts 6 & 7)

**Date:** 2026-12-25  
**Modules:** `backend/app/services/community_signal_service.py`, `backend/app/api/v1/endpoints/community.py`, `frontend/src/pages/CommunityEvidencePage.jsx`

---

## 1. Anonymous Early-Signal Workflow & Delayed Future News Matching

```mermaid
flowchart TD
  SUB["Anonymous EN/KN Report + Optional Media (No Login Required)"] --> VAL["Validate Format/Magic Bytes + Strip EXIF/GPS + Screen Abuse/PII"]
  VAL --> SEG["Segregated Storage: community_reports (Public ID CS-*) + community_report_private_meta"]
  SEG --> INIT["Initial Status: UNVERIFIED_COMMUNITY_REPORT"]
  INIT --> MATCH0["Check Existing Stored News (Preserve Unmatched as Early Lead)"]
  NEWS["Future Article Enters Live News DB"] --> MATCHN["Multi-Factor Delayed Matcher (Entity + Location + Time + Numbers + EN/KN Tokens)"]
  MATCHN --> REL["COMMUNITY_REPORT_TO_NEWS_MATCH (Status -> POTENTIAL_NEWS_MATCH, Never Auto-Confirmed)"]
  REL --> REV["Authorized Reviewer Console (Early-Signal Precedence Check + Moderation)"]
  REV --> PUB["Optional Reviewer-Approved Redacted Public Summary"]
```

---

## 2. Four Strictly Separated Access Views

1. **`PUBLIC SUBMISSION FORM`** (`POST /api/v1/community/reports`): Mobile-friendly EN/KN intake requiring zero identity; returns unpredictable random `public_report_id` (`CS-<12 hex>`) and one-time secret `receipt_token` (stored hashed via SHA-256) plus honest anonymity limitations notice.
2. **`SUBMITTER RECEIPT STATUS`** (`GET /api/v1/community/reports/status/{id}`, `DELETE` with `X-Receipt-Token`): Returns safe status & match count only — NEVER exposes private exact location, contact, observations, internal IDs, or storage paths.
3. **`REDACTED PUBLIC SUMMARY`** (`GET /api/v1/community/public`): Displays ONLY reviewer-approved redacted summaries (phone/email auto-redacted; `is_public_summary_approved = 1`). Raw unverified reports and personal allegations are NEVER exposed publicly.
4. **`AUTHORIZED REVIEWER CONSOLE`** (`/api/v1/community/reviewer/*`): Strictly gated by `require_current_user` JWT (`401` if anonymous). Shows early-signal timestamp assessment (`event_occurred_at` vs `submitted_at` vs `article.published_at`), `COMMUNITY_REPORT_TO_NEWS_MATCH` evidence & differences, automated abuse/PII flags, and moderation audit trail.

---

## 3. Controlled Matching Evaluation (`outputs/v25_live_and_community_eval.json`)

- **EN + KN Delayed Matching:** `TP = 2, FP = 0, FN = 0` (**Precision = 1.00, Recall = 1.00, F1 = 1.00**), **False Community Match Rate = `0.00`** (0/2 unrelated articles).
- **Early-Signal Integrity:** Only sets `reported_before_article_published = True` when `submitted_at < article.published_at` with verified timestamps, and explicitly notes this does NOT imply event prediction.
- **External Real-World Evaluation:** **`PENDING EXTERNAL VALIDATION`**.
