# TruthLens 2.6 — Comprehensive Automated Testing & Live Browser UAT Report

**Branch:** `feature/truthlens-2.6-evidence-reliability`  
**Date (UTC):** 2026-12-25

---

## 1. Automated Verification Summary

| Test / Evaluation Suite | Command Executed | Outcome |
|---|---|---|
| **Full Backend Regression Suite (`v2.0`–`v2.6`)** | `python -m pytest backend/tests/ -q --tb=short` | **56 passed, 0 failed** (`49.71s`) |
| **Post-UAT Visual-Debunk Regression (`v2.5`+`v2.6`)** | `python -m pytest backend/tests/test_truthlens_v26.py backend/tests/test_truthlens_v25.py -q` | **10 passed, 0 failed** (`28.26s`) |
| **Frontend Vitest Suite** | `cd frontend; npm test` | **10 passed, 0 failed** (`7.55s`) |
| **Frontend Vite Production Build** | `cd frontend; npm run build` | **Succeeded** (`8.92s`, `412.59 kB` core bundle, route-split) |
| **Frontend Dependency Audit** | `cd frontend; npm audit --json` | **0 vulnerabilities** (`0` critical/high/moderate/low) |
| **15-Scenario Adversarial Verification Harness** | `python experiments/evaluate_truthlens_26_verification.py` | **15/15 passed** (controlled fixtures only; `0%` false contradiction / `0%` false support) |
| **11-Scenario Adversarial Community Harness** | `python experiments/evaluate_truthlens_26_community.py` | **11/11 passed** (matching P/R = `1.0`, FMR = `0.0`, EICAR & quarantine verified) |
| **Bilingual Benchmark Audit & Diagnostics** | `python experiments/evaluate_truthlens_26_bilingual_benchmark.py` | Schema valid, kappa verified, **`0 / 500` human rows (`PENDING_EXTERNAL_VALIDATION`)** |
| **Live Source Diversity Audit** | `source_diversity_service.evaluate_diversity()` | Live DB audited (`11` feeds -> `6` true healthy original publishers, `HHI = 2474.8–2486.4`) |
| **Alembic `0001 -> 0006 -> 0005 -> 0006`** | Inside `test_truthlens_v26.py` | **Passed** (non-destructive additive columns verified) |
| **SQLite Pre-Change Online Backup** | `python scripts/backup_database.py` | **Passed** (`backups/truthlens_sqlite_20261225T122413Z.db`, `PRAGMA integrity_check=ok`) |

---

## 2. Live Browser End-to-End UAT Results (`http://127.0.0.1:5173` + `http://127.0.0.1:8000`)

Executed live in a real Chromium browser against the restarted TruthLens 2.6 FastAPI backend and Vite frontend with **0 browser console errors**:

| Step | Route / Workflow | Observed Evidence | Status |
|---|---|---|---|
| **1** | `/live-news` | Sidebar displays `TruthLens Reliability 2.6`; zero Narrative Evolution links; SSE `Live (SSE Active)` received `+3 live update(s)` automatically (`199 / 199` completed, `0` failed, `HEALTHY: 9 · BLOCKED: 1 · NOT_FOUND: 1`). | **PASS** |
| **2** | DB Verification Drawer + Save Investigation | Opened strict DB-only drawer (`Scanned 197 DB articles`, disclaimer shown), clicked **Save Investigation** -> saved cleanly as `INV-DB-20261225124609-ABB2F5`. *Bonus real-world catch:* spotted Alt News visual-debunk contradicting a mainstream news explainer -> fixed immediately in `db_only_verification_service.py` + regression test! | **PASS** |
| **3** | `/information-dna` (from Live News card) | Traced `DNA-20261225124617-E9B0CF`; displayed `Earliest Discovered Report (NOT confirmed original)` and non-fabricated timestamp caveats cleanly. | **PASS** |
| **4** | `/sources` (Source Diversity Dashboard) | Rendered **Publisher & Source Diversity Evaluation** with live metrics (`208` stored articles audited after live poll cycle, `9/11` healthy feeds, `6` true original publishers, `HHI 2486.4`, `88.46% EN / 8.65% KN / 2.88% Mixed`, parent-org share bars, and all 6 explicit diversity limitations). | **PASS** |
| **5** | `/community-evidence` | Verified Privacy & Anonymity notice + ClamAV unavailable/quarantine disclosure; submitted anonymous report -> `CS-E54AF7012B48`; checked receipt status -> zero email leakage (`browser-uat-private@example.org` withheld); verified unauthenticated Reviewer Console returned HTTP `401`. | **PASS** |
| **6** | `/history` | Confirmed saved `[DB Verification]` investigation `INV-DB-20261225124609-ABB2F5` appeared at top of Investigation History. | **PASS** |
| **7** | `/system-health` | Confirmed SQLite connected (`29` tables, `9` investigations), scheduler `Running (Cycles: 5)`, queue `199 done / 0 failed`, SSE `Latest Seq: #635`, honest PyTorch unavailable disclosure. | **PASS** |

*Minor non-blocking observations recorded honestly:*
1. Local untracked `backend/.env` contains `VERSION=2.3.0`, which overrides `config.py`'s `2.6.0` default in `/api/v1/system/status` (kept untouched to respect user local `.env`).
2. `SourceManagementPage.jsx` showed a redundant `(Aggregator)` label next to `Google News (Aggregator)` in the UAT screenshot -> fixed immediately post-UAT and rebuilt cleanly.
