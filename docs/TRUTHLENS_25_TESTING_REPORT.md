# TruthLens 2.5 — Comprehensive Testing, Evaluation & Live UAT Report (Parts 11 & 12)

**Date:** 2026-12-25  
**Branch:** `feature/truthlens-2.5-live-community-intelligence`

---

## 1. Automated Backend Suite (`pytest`) — **50 / 50 PASSED**

Command executed:
```powershell
python -m pytest backend/tests/test_truthlens_v2.py backend/tests/test_truthlens_v21.py backend/tests/test_truthlens_v22.py backend/tests/test_truthlens_v23.py backend/tests/test_truthlens_v24.py backend/tests/test_truthlens_v25.py -v
```
Result: **`50 passed, 4 warnings in 37.90s`** (0 failures, 0 skipped).

| Suite File | Tests Passed | Scope Verified |
|---|---|---|
| `test_truthlens_v2.py` | 24 / 24 | Core EN/KN verification, 9 verdicts, SSRF (7 vectors), auth, uploads, history, 29-table DB health. |
| `test_truthlens_v21.py` | 5 / 5 | 29-table init, forensic screening, emotion intelligence, sufficiency regimes, concurrency. |
| `test_truthlens_v22.py` | 3 / 3 | Unified Start Investigation routing, multimodal uploads, privacy retention & backup. |
| `test_truthlens_v23.py` | 5 / 5 | Private isolation, citation provenance, job cancellation, Alembic `0003` migration. |
| `test_truthlens_v24.py` | 9 / 9 | Preserved B1/B7/B10 fixes, Verdict Stability Explorer (`403` isolation), and decoupled Information DNA scenarios. |
| `test_truthlens_v25.py` | 4 comprehensive end-to-end suites | Narrative retirement (`404`), Source Management (`7` health states, safe poll bounds, SSRF reject), Strict DB-Only Verification (all `6` verdicts, self-exclusion, PTI wire non-double-counting, restart recovery, direct `from-news` DNA bridge), Community Signal (malicious `.exe`/magic-byte reject, verified **0 EXIF tags** on redacted JPEG, `401` reviewer auth, delayed news matching `reported_before_article_published=True`, self-delete), and non-destructive Alembic `0004 -> 0005` upgrade & rollback. |

---

## 2. Frontend Suite (`Vitest`) & Production Build (`Vite 6.4.6`)

- **`npm test`:** **`9 passed (9)`** in `7.10s` (`TruthLensApp.test.jsx`: StartInvestigation, EvidenceCard, InvestigationResultView + VerdictStabilityExplorer, DeepfakePage, LiveNewsPage, CommunityEvidencePage, SourceManagementPage, SystemHealthPage, InformationDnaPage).
- **`npm run build`:** **`built in 6.28s`**, 0 warnings/errors, route-split entry `index-*.js` = **412.58 kB (136.71 kB gzipped)**; `LiveNewsPage` = `17.02 kB`, `CommunityEvidencePage` = `18.54 kB`, `SourceManagementPage` = `7.23 kB`, `SystemHealthPage` = `5.65 kB`, `InformationDnaPage` = `20.12 kB`.

---

## 3. Controlled Research Evaluation (`outputs/v25_live_and_community_eval.json`)

> **Scope Disclosure:** Synthetic controlled fixtures strictly separated from real-world news & external human evaluation (`PENDING EXTERNAL VALIDATION`).

| Metric | Measured Result |
|---|---|
| Ingestion + Automatic DB-Only Processing Latency (`p50` / `p95`) | **37.06 ms / 60.72 ms** |
| Live SSE Event Publish & Fallback Query Latency (`p50` / `p95`) | **7.62 ms / 10.19 ms** |
| Strict DB-Only Verification — English (EN) | **4 / 4 (1.00)** |
| Strict DB-Only Verification — Kannada (KN) | **2 / 2 (1.00)** |
| DB-Only Verification False Contradiction Rate | **0.00** |
| Community Signal Delayed Matching (EN + KN) | **P = 1.00, R = 1.00, F1 = 1.00** (`TP=2, FP=0, FN=0`) |
| False Community Match Rate | **0.00 (0 / 2 unrelated articles)** |
| Background Job Restart Recovery | **`verified: true` (`recovered_completed: 11`)** |

---

## 4. Live End-to-End Browser UAT (`http://127.0.0.1:5173` + FastAPI `http://127.0.0.1:8000`)

Verified interactively via built-in browser (host-observed origin `http://127.0.0.1:5173`, zero unhandled errors, screenshot captured):
1. **`/live-news` Real-Time SSE Streaming Without Refresh:** Confirmed 7 TruthLens 2.5 sidebar items (and absence of Narrative Intelligence), live SSE badge **`Live (SSE Active)`** incrementing live from `+1` to **`+17 live update(s)`** and updating **`Stored Articles / Completed: 95 / 25 -> 95 / 40`** automatically! Clicked **DB Verification** on a live Kannada OneIndia article (`SUPPORTED BY DATABASE REPORTS`, scanned 94 DB articles, disclaimer displayed) and **Info DNA** (navigated cleanly to `/information-dna?id=DNA-20261225100134-C95592`).
2. **`/community-evidence` Anonymous Submission & Reviewer Auth:** Submitted anonymous report -> `CS-2BFC5AA9BE32` + one-time `receipt_token` + `UNVERIFIED_COMMUNITY_REPORT`; unauthenticated Reviewer Console returned `HTTP 401` with zero private data leaked.
3. **`/sources` Real Upstream Feed Health (11 sources):** **9 `HEALTHY`** (Alt News, BBC News India, Factly, Google News Kannada, OneIndia Kannada, The Hindu ×3, Indian Express), **1 `BLOCKED`** (PIB India `HTTP 403`), **1 `NOT_FOUND`** (Vijaya Karnataka `HTTP 404`).
4. **`/system-health` Live Telemetry:** Database `connected (sqlite)` (`29 tables`), Ingestion Scheduler `Running` (`Cycles: 1`), Verification Queue `65 done / 0 failed`, Live SSE Stream `Latest Seq: #228`, `PyTorch Models Loaded: Yes`.
