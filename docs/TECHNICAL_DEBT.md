# TruthLens Technical Debt & Structural Defect Register

**Audit Date:** 2026-12-23

---

## 1. Architectural & Structural Debt

1. **Dual Conflicting Brandings & Router Collisions**:
   - The backend mixes legacy "NarrativeFlux" routers (`backend/app/routers/*`), duplicate static JSON routers (`sample_api.py` mounted at both `/` and `/api`), `observatory.py`, `validation.py`, and newer "TruthLens" v1 routers (`backend/app/api/v1/*`).
   - Concrete route collisions in `main.py`:
     - `GET /channels` (defined in both `sample_api.py` [6 channels] and `channels.py` [8 channels])
     - `GET /clusters` (defined in both `sample_api.py` and `clusters.py`)
     - `GET /fact-checks` and `/fact-checks/{id}` (defined in both `sample_api.py` and `factchecks.py`)
     - `GET /rrds`, `/unresolved-stories`, `/contagion` (defined in `sample_api.py`, `observatory.py`, and `validation.py`)
2. **Two Competing Server Entrypoints**:
   - Both `backend/app.py` (`host=0.0.0.0, reload=True`) and `backend/run_server.py` (`host=127.0.0.1, reload=False`) exist with different `sys.path` manipulations.
3. **Unused / Dead Code & Duplicate Components**:
   - Frontend has two `Navbar.jsx` files (`components/Navbar.jsx` and `components/common/Navbar.jsx`), two `Sidebar.jsx` files (`components/Sidebar.jsx` and `components/common/Sidebar.jsx`), and an unused `HomePage.jsx` alongside the 984-line `LandingPage.jsx`.
   - Many legacy components (`BiasLeaderboard.jsx`, `ChyronDivergenceView.jsx`, `ClusterMap.jsx`, `EventLiveAnalyzer.jsx`, `FactCheckPanel.jsx`, `FilterBar.jsx`, `FramingSpreadView.jsx`, `InferencePlayground.jsx`, `ModelMetricsPanel.jsx`, `TimelineDriftView.jsx`, `ValidationView.jsx`) are orphaned or disconnected from the new product vision.
   - `frontend/dist/` contains stale compiled assets and duplicate `.mp4`/`.jpg` media totaling >3 MB committed into the archive.
4. **Hardcoded Machine-Specific Absolute Paths**:
   - `backend/app/routers/validation.py`: `C:\Users\Pragna\.gemini\antigravity\scratch\narrativeflux`
   - `backend/app/services/affective_service.py`: `C:\Users\Pragna\Downloads\tru\...` and `C:\Users\Pragna\Downloads\Regional Language Sentimental Anlysis\...`
   - `src/validation/ablation_and_baselines.py` and all 14 `experiments/**/*.py` files: `C:\Users\Pragna\Downloads\TruthLens__Project`
5. **Missing Dependency & Migration Infrastructure**:
   - No `requirements.txt` (breaks `backend/Dockerfile` and local onboarding).
   - No database layer, ORM models, or Alembic migrations.
   - No `.env` loading in `backend/app/core/config.py`.
6. **Silent Failure Masking**:
   - `inference_service.py` catches all exceptions and returns hardcoded `0.92` verdicts.
   - `frontend/src/services/api.js` catches every HTTP/network failure and fabricates full responses, masking outages and displaying fake results as live.
7. **Inconsistent API & Verdict Contracts**:
   - `audit_schema.py` uses `TRUE / FALSE / PARTIALLY TRUE / MISLEADING / INSUFFICIENT EVIDENCE / INSTITUTIONAL STANCE CONFLICT` while `analyzer.py` returns `"VERIFIED & CONSISTENT..."` / `"CONTRADICTS OFFICIAL..."` and `inference_service.py` returns `supported / contradicted / unverifiable`.
   - None of them distinguish `OUTDATED_INFORMATION`, `OPINION_OR_NON_FACTUAL`, `SATIRE_OR_PARODY`, or `UNVERIFIABLE` vs `INSUFFICIENT_EVIDENCE`.
8. **Missing Test Coverage**:
   - Only one procedural script (`backend/test_api.py`), which fails against current route collisions and does not use `pytest` assertions cleanly, with zero tests for evidence relevance, abstention, multimodal processing, Kannada handling, persistence, or security.
