# TruthLens 2.1 — Independent Innovation Validation & Bilingual Benchmark Specification

**Date:** 2026-12-23  
**Artifacts:** `outputs/v21_real_validation.json`, `outputs/v21_whisper_and_relevance_check.json`, `data/benchmarks/bilingual_500_schema.json`, `data/benchmarks/bilingual_500_annotation_template.csv`

---

## 1. Independent Validation of the Three Innovations (Phase 6)

### Innovation 1: Evidence Conflict Graph (`backend/app/services/conflict_graph_service.py`)

| Test Scenario | Nodes | Edges | Supporting Links | Contradicting Links | Context Links | Outcome |
|---|---|---|---|---|---|---|
| Contradicted 18% GST Claim | `17` | `16` | `0` | `3` (PIB, PTI, Finance Min.) | `3` (BOOM, Alt News, Newschecker) | **PASS** — Every edge traceable to a real retrieved passage & publisher |
| Supported Union Budget Rs 11.11 Lakh Crore Claim | `16` | `15` | `2` (PTI, Finance Min.) | `0` | `4` | **PASS** — Supporting & contextual edges separated accurately |
| Shared-Lineage Syndication Dedup (`test_source_independence_deduplicates_shared_lineage`) | Clustered | `SHARED_ORIGIN` edge | Counted as 1 independent cluster | — | — | **PASS** — Duplicated wire dispatches do not inflate corroboration |
| Unrelated Claim Abstention (`INSUFFICIENT_EVIDENCE`) | Claim-only | `0` substantive edges | `0` | `0` | `0` | **PASS** — No fabricated evidence graph generated when abstaining |

### Innovation 2: Cross-Lingual Claim Consistency (`backend/app/services/cross_lingual_service.py`)

| Test Regime (EN ↔ KN Pair) | Observed Classification | Verified Behavior |
|---|---|---|
| Consistent EN ↔ KN (Union Budget 2024 Rs 11.11 lakh crore) | `CONSISTENT` / `CONTEXTUAL_OR_EDITORIAL_DIFFERENCE` (0 factual differences) | Zero false misinformation flags on translation phrasing |
| Numerical Discrepancy (Rs 11.11 lakh crore vs Rs 99.50 lakh crore) | **`FACTUAL_DISCREPANCY_DETECTED`** | Exact numeric divergence (`['11.11']` vs `['99.50']`) isolated |
| Scope Quantifier Asymmetry (`"conditional loan relief for eligible farmers"` vs `"ಎಲ್ಲಾ ರೈತರ ಸಂಪೂರ್ಣ ಸಾಲ ಮನ್ನಾ"`) | **`CONTEXTUAL_OR_EDITORIAL_DIFFERENCE`** | Correctly flags universal quantifier `"ಎಲ್ಲಾ"` without inventing a contradiction verdict |
| Different Topics (ISRO Chandrayaan-3 vs Bengaluru Metro fare) | **`DIFFERENT_TOPICS`** | Refuses false alignment across unrelated stories |

### Innovation 3: Evidence Sufficiency & Abstention Engine (`backend/app/services/verification_service.py`)

Independently validated across all **6 required evidence regimes** in `backend/tests/test_truthlens_v21.py::test_innovations_6_sufficiency_regimes_and_cross_lingual` and live verification runs:

| # | Sufficiency Regime | Expected Behavior | Observed Output | Result |
|---|---|---|---|---|
| 1 | **High-quality multi-source** (2 independent high-weight aligned sources) | Sufficient (`strong`), no abstention | `is_sufficient=True`, `sufficiency_level="strong"`, `abstained=False` | **PASS** |
| 2 | **Weak relevance** (`rerank_score=0.21`) | Abstain (`INSUFFICIENT_EVIDENCE`) | `abstained=True`, `is_sufficient=False` | **PASS** |
| 3 | **Conflicting evidence** (1 supporting + 1 contradicting independent source) | `contradiction_level = 0.5`, surface disagreement | `dimensions.contradiction_level == 0.5` | **PASS** |
| 4 | **Outdated evidence** (`temporal_status="year_mismatch"`) | `temporal_validity_ratio = 0.0` | `dimensions.temporal_validity_ratio == 0.0` | **PASS** |
| 5 | **Duplicate syndicated evidence** (2 passages, 1 independent cluster) | Count only `1` independent source (downgrade from `strong` to `moderate`) | `independent_source_count == 1`, `sufficiency_level == "moderate"` | **PASS** |
| 6 | **No evidence / unrelated claim** (Pacific Ocean neon castle 2026) | Explicit abstention (`INSUFFICIENT_EVIDENCE`), zero fabricated probabilities | `overall_verdict == "INSUFFICIENT_EVIDENCE"` | **PASS** |

---

## 2. Independent 500-Claim Bilingual Evaluation Benchmark (Phase 5)

**Benchmark Status:** **`PENDING_HUMAN_DATA_COLLECTION`**

In strict compliance with TruthLens Research Integrity Rules:
- We **did NOT** duplicate the existing 34 ground-truth records or 66 in-domain pairs to artificially reach 500 claims.
- We **did NOT** fabricate synthetic human annotators or synthetic inter-annotator agreement scores.
- Instead, we delivered the complete, audit-ready evaluation schema and bilingual annotation workflow:
  - **Schema:** `data/benchmarks/bilingual_500_schema.json` (defines 250 English + 250 Kannada claims across all 8 TruthLens verdict classes, event-disjoint `event_cluster_id` splits, publisher-aware tracking, primary source URLs, dual independent annotator IDs, Cohen's κ adjudication protocol, and required metrics: Macro-F1, Per-class P/R/F1, Confusion Matrix, Retrieval Recall@K, MRR, Citation Correctness, Abstention Coverage, Selective Accuracy, and language-stratified EN vs KN scores).
  - **Annotation Workbook Template:** `data/benchmarks/bilingual_500_annotation_template.csv`.

Once bilingual human annotators complete the 500-claim annotation protocol under event-disjoint splits, the existing TruthLens evaluation pipeline can score the frozen system without tuning on test splits.
