# TruthLens 2.4 — Performance & Bundle Optimization Report (Parts B9 & G)

**Date:** 2026-12-25  
**Benchmark Script:** `experiments/evaluate_truthlens_24_narrative_and_dna.py`  
**Artifact:** `outputs/v24_performance_benchmark.json`  
**Canonical SQLite DB Verified:** `backend/data/truthlens.db` (online backup verified: `7,819,264` bytes, `PRAGMA integrity_check=ok`)

---

## 1. Frontend Route-Level Code Splitting (Part B9)

Refactored `frontend/src/App.jsx` from eager static imports of 15 pages to `React.lazy()` + `<Suspense>` across all 17 routes (`vite v6.4.6` production build in `9.18s`):

| Metric / Chunk | TruthLens 2.3 (Before) | TruthLens 2.4 (After) | Improvement |
|---|---|---|---|
| **Initial Entry JS (`index-*.js`)** | ~1,004 kB (monolithic; Vite >500 kB warning) | **411.36 kB (136.31 kB gzip)** | **-59.0% initial JS**; zero >500 kB warnings |
| **Chart Vendor (`BarChart-*.js`)** | Bundled into initial load | **438.99 kB (127.08 kB gzip)** lazy-loaded only on chart routes | Eliminated from first paint on non-chart routes |
| **Narrative Intelligence Route** | N/A | **23.08 kB (6.59 kB gzip)** lazy chunk | Fast route navigation |
| **Information DNA Route** | N/A | **20.15 kB (5.80 kB gzip)** lazy chunk | Fast route navigation |
| **Other 14 Lazy Routes** | Bundled into initial load | **1.52 kB – 39.22 kB** each | Loaded strictly on demand |

---

## 2. Backend Realistic Workload Measurements

| Workload | Measured Metric | Result |
|---|---|---|
| **12-Article Mixed EN/KN Narrative Evolution Batch** (`POST /api/v1/narratives`) | Latency p50 / p95 | **358.61 ms / 388.36 ms** |
| **12-Article Mixed EN/KN Information DNA Batch** (`POST /api/v1/dna`) | Latency p50 / p95 | **323.84 ms / 352.05 ms** |
| **Concurrent Burst (8 Narrative Requests × 4 Worker Threads)** | Success / Wall Time / Throughput | **8/8 HTTP 201** · **0.817 s** · **9.79 req/s** |
| **Python Traced Memory (`tracemalloc`)** | Current / Peak | **3.34 MB / 4.07 MB** |
| **Bounded Ingestion Safety Cap** | Max articles per investigation | **25 articles** (Pydantic + service cap) |

---

## 3. Scalability Boundaries (Honest Assessment)

- Single-node SQLite with WAL/FK handles concurrent local workloads cleanly (`9.79 req/s` for 4-article narrative comparisons), but **multi-worker horizontal production scaling** requires PostgreSQL + Redis/Celery staging (currently **`BLOCKED`** on this local Windows workstation without an external staging host).
