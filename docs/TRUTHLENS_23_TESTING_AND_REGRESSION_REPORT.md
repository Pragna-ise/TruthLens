# TruthLens 2.3 — Testing & Regression Report

**Date:** 2026-12-23 · **Branch:** `feature/truthlens-2.3-reliability`  
**Policy:** Zero deleted tests, zero weakened assertions, zero mocked claims presented as real external-provider or model validation.

---

## 1. Automated Test Execution Summary

| Test Suite | Command | Total | Passed | Failed | Skipped | Blocked | Duration |
|---|---|---|---|---|---|---|---|
| **Backend v2.0 Regression** (`test_truthlens_v2.py`) | `pytest backend/tests/test_truthlens_v2.py` | 24 | **24** | 0 | 0 | 0 | Included below |
| **Backend v2.1 Regression** (`test_truthlens_v21.py`) | `pytest backend/tests/test_truthlens_v21.py` | 5 | **5** | 0 | 0 | 0 | Included below |
| **Backend v2.2 Regression** (`test_truthlens_v22.py`) | `pytest backend/tests/test_truthlens_v22.py` | 3 | **3** | 0 | 0 | 0 | Included below |
| **Backend v2.3 Reliability & Security** (`test_truthlens_v23.py`) | `pytest backend/tests/test_truthlens_v23.py` | 5 | **5** | 0 | 0 | 0 | — |
| **Combined Backend Pytest Total** | `pytest test_truthlens_v2..v23.py -v` | **37** | **37** | **0** | **0** | **0** | `41.30 s` |
| **Frontend Vitest Suite** (`TruthLensApp.test.jsx`) | `cd frontend; npm test` | **5** | **5** | **0** | **0** | **0** | `72.33 s` |
| **Frontend Production Build** | `cd frontend; npm run build` | 1 | **1** (`2,679` modules) | 0 | 0 | 0 | `2m 19s` |
| **Real ML + 6-Media + Live RSS Suite** | `validate_real_models_and_multimodal.py` + `verify_whisper_and_relevance.py` | 6 media + 4 PyTorch + 11 RSS | **PASS** (9/11 RSS `200 OK`; 2 upstream 403/404) | 0 | 0 | 2 upstream RSS | Prior verified artifacts |
| **Diagnostics & Concurrency Benchmark** | `evaluate_truthlens_23_diagnostics.py` | 4 harnesses | **4** (`8/8` concurrent `200 OK`, `4.21 req/s`) | 0 | 0 | 0 | `13 s` |
| **External PostgreSQL / Redis / Paid API Integration Tests** | N/A | — | 0 | 0 | 0 | **Blocked** | PostgreSQL, Redis, `GOOGLE_FACTCHECK_API_KEY`, `NEWS_API_KEY` absent on local host |

---

## 2. Genuine Regressions Caught & Fixed During TruthLens 2.3 (No Weakened Assertions)

1. **`NameError: eval_claim` in `verification_service.py:121`:** Caught immediately by `evaluate_truthlens_23_diagnostics.py`; corrected to `evaluated_claim`.
2. **Stance Polarity & Generic-Token Overlap Bug (`AUD-02`):** `test_aud02_drought_relief_contradicted_not_misleading_and_aud03_claim_dedup` failed (`PARTIALLY_SUPPORTED` instead of `CONTRADICTED`) because one-sided recall overlap allowed an unrelated 18% GST fact-check (`PIB-FC-2024-001`) to align with a drought-relief claim on generic tokens (`"central"`, `"all"`, `"2024"`). Fixed at root cause by switching proposition alignment to **symmetric Dice/F1 overlap** excluding generic/quantifier tokens — fixing BOTH `test_aud02` AND `test_video_upload_real_opencv_sampling_and_job_queue`, yielding **`37 / 37 PASSED`**.
3. **Vitest Query Specificity (`TruthLensApp.test.jsx`):** `getByText(/ಸಾಕ್ಷ್ಯದಿಂದ ಬೆಂಬಲಿತವಾಗಿದೆ/)` matched both the Kannada VerdictBadge and Kannada Reasoning Summary; updated to `getAllByText(...).length >= 2`, yielding **`5 / 5 PASSED`**.

---

## 3. Gate G10 Verdict

- **Gate G10 (Regression & Integration Testing):** **`PASSED`** for all local/offline/public-RSS/SQLite/Vitest automated tests (`37/37` backend + `5/5` frontend + `npm run build` + real PyTorch/Whisper/EasyOCR/FFmpeg/YuNet validation); external PostgreSQL/Redis/paid-API integration remains explicitly **`BLOCKED`** on external infrastructure.
