# TruthLens 2.4 — Comprehensive Testing & Regression Report (Part F & Live UAT)

**Date:** 2026-12-25  
**Branch:** `feature/truthlens-2.4-narrative-intelligence`

---

## 1. Automated Backend Suite (`pytest`) — **52 / 52 PASSED**

Command executed:
```powershell
python -m pytest backend/tests/test_truthlens_v2.py backend/tests/test_truthlens_v21.py backend/tests/test_truthlens_v22.py backend/tests/test_truthlens_v23.py backend/tests/test_truthlens_v24.py -v
```
Result: **`52 passed, 3 warnings in 39.09s`** (0 failures, 0 skipped).

| Suite File | Tests Passed | Scope Covered |
|---|---|---|
| `test_truthlens_v2.py` | 24 / 24 | Core EN/KN language detection, claim extraction, retrieval gating, lineage dedup, 9-class verdicts, SSRF (7 vectors), auth, image/audio/video uploads, history & reviews, 20-table health check. |
| `test_truthlens_v21.py` | 5 / 5 | 20-table DB init, YuNet/ELA/video forensic screening, EN/KN/audio/video emotion intelligence, 6 sufficiency regimes, concurrency & user isolation. |
| `test_truthlens_v22.py` | 3 / 3 | Unified Start Investigation routing, multimodal media alignment, owner-enforced deletion, privacy retention, online SQLite backup. |
| `test_truthlens_v23.py` | 5 / 5 | Private record isolation, drought-relief contradiction precision, citation provenance tags, job cancellation, Alembic `0003` non-destructive upgrade. |
| `test_truthlens_v24.py` | 15 test functions covering **40+ v2.4 scenarios** | B10 canonical DB path consistency, B1 actor-swap abstention, B7 RSS health taxonomy, Part D Verdict Stability Explorer & `403` ownership, **all 20 Part-F Narrative Evolution scenarios**, **all 20 Information DNA scenarios**, and **non-destructive Alembic `0003 -> 0004` upgrade & rollback** preserving v2.3 rows. |

---

## 2. Automated Frontend Suite (`Vitest`) & Production Build

- **Command (`frontend/`):** `npm test` -> **`8 passed (8)`** in `8.11s` (`src/__tests__/TruthLensApp.test.jsx`: 5 v2.3 regression tests + 3 new v2.4 tests for `NarrativeIntelligencePage`, `InformationDnaPage`, and `VerdictStabilityExplorer`).
- **Command (`frontend/`):** `npm run build` (`vite v6.4.6`) -> **`built in 9.18s`**, 0 warnings/errors, core JS entry split to **411.36 kB (136.31 kB gzipped)** (down from ~1,004 kB in v2.3).
- **Command (`frontend/`):** `npm audit` -> **`found 0 vulnerabilities`** (177 packages audited; fixed all 5 v2.3 advisories including critical `vite <=6.4.5`).

---

## 3. Live End-to-End Browser UAT (`http://127.0.0.1:5173` + FastAPI `http://127.0.0.1:8000`)

Executed interactively via built-in browser against live Vite + FastAPI servers (zero failed network requests, HTTP 200/201 across all calls):
1. **`/narrative-intelligence` route & sidebar:** Lazy-loaded cleanly; sidebar displays **Narrative Intelligence** and **Information DNA**.
2. **Bilingual EN/KN Narrative Comparison:** Submitted `The Hindu` (EN) + `Prajavani` (KN) on Union Budget 2024 (`POST /api/v1/narratives` -> `201`). Verified metric cards (`2/1` articles/clusters, `1/0` cross-lingual/unresolved), `EVT-01` cluster, side-by-side EN/KN original texts, and Source Dependency SVG graph.
3. **1-Click Bridge -> `/information-dna?id=...`:** Clicked **Trace Origin in Information DNA** (`POST /api/v1/dna/from-narrative/...` -> `201`), verified `Earliest Discovered Report (NOT confirmed original)`, exact traceable independence counts (`2/2` articles/publishers, `2` identifiable originals, `1/0` primary/syndicated), interactive Information DNA SVG, propagation timeline, and `possible cross lingual similarity`.
4. **`/verify` + Verdict Stability Explorer:** Submitted Union Budget 2024-25 claim (`POST /api/v1/verify/claim` -> `200`), confirmed **Verdict Stability Explorer** rendered real supporting/contradicting sources, explicitly labeled **`HYPOTHETICAL SCENARIO (NOT EVIDENCE)`**, and **`NOT a probability simulator`**.

---

## 4. Fixture Separation Guarantee

All synthetic test fixtures (`backend/tests/test_truthlens_v24.py` and `experiments/evaluate_truthlens_24_narrative_and_dna.py`) are strictly isolated in temporary SQLite databases and explicitly labeled `MANUALLY_VERIFIED_SYNTHETIC_CONTROLLED_FIXTURES`, never mixed with live ingested RSS articles or misrepresented as an external human benchmark.
