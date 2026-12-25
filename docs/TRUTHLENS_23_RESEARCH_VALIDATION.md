# TruthLens 2.3 — Research Dataset & Independent Validation Report

**Date:** 2026-12-23 · **Branch:** `feature/truthlens-2.3-reliability`  
**Artifacts:** `data/benchmarks/bilingual_500_schema.json`, `data/benchmarks/bilingual_500_annotation_template.csv`, `experiments/evaluate_bilingual_benchmark.py`, `outputs/v22_bilingual_benchmark_report.json`, `outputs/v23_claim_and_bilingual_diagnostic.json`

---

## 1. Strict Scientific Honesty Statement

TruthLens 2.3 **DOES NOT** claim scientific benchmark validation from small internal diagnostics:
- The 500-claim independent bilingual benchmark (`250 EN + 250 KN`) remains **`PENDING_HUMAN_DATA_COLLECTION`** (`dual_human_annotated_rows = 0`, `0` fabricated annotations, `0` duplicated records).
- The legacy 66-pair in-domain corpus (~22 unique claims) and 480-pair synthetic-noise evaluation are kept strictly separate and NEVER merged or presented as unseen real-world generalization.
- All local experiments run in TruthLens 2.3 are explicitly tagged **`INTERNAL_CONTROLLED_DIAGNOSTIC_ONLY`**.

---

## 2. Reproducible Benchmark & Leakage-Prevention Infrastructure (Implemented & Verified)

- **Schema (`data/benchmarks/bilingual_500_schema.json`) & Template (`bilingual_500_annotation_template.csv`):** Stores original claim, language (`en`, `kn`, `mixed`), `event_cluster_id`, publisher, claim category, dual independent annotator IDs (`annotator_1_id`, `annotator_2_id`), supporting/contradicting source URLs, disagreement flag, final adjudicated label, and annotation date.
- **Automated Leakage Gate (`experiments/evaluate_bilingual_benchmark.py`):** Checks cross-split `event_cluster_id` overlap (`event_disjoint_leakage_detected: false`), computes stratified English and Kannada Precision, Recall, Macro-F1, Per-Class F1, Confusion Matrix, Retrieval Recall@1/5, MRR, Citation Correctness, Abstention Coverage, and Selective Accuracy.

---

## 3. Separate Language Diagnostic Results (Internal Development Only — NOT a Benchmark)

| Language Slice | Diagnostic Artifact | Cases (`n`) | Exact Match | Avg Latency | Key Honest Findings |
|---|---|---|---|---|---|
| **English (`en`)** | `outputs/v23_claim_and_bilingual_diagnostic.json` | 8 | `6 / 8` (`75.0%`) | `956.1 ms` | `EN-4` (mixed 2-claim article) returned `PARTIALLY_SUPPORTED`; `EN-3` (drought relief) hit competing contextual signal (`PARTIALLY_SUPPORTED`) |
| **Kannada (`kn`)** | `outputs/v23_claim_and_bilingual_diagnostic.json` | 5 | `5 / 5` (`100.0%`) | `918.3 ms` | Clean handling of Supported, Contradicted, Abstention, Opinion, Satire; however local `FramingAdapterHead` degrades on pure Kannada (`conf=0.23`) and IndicWhisper is absent |
| **Code-Mixed (`mixed`)** | `outputs/v23_claim_and_bilingual_diagnostic.json` | 2 | `2 / 2` (`100.0%`) | `1903.6 ms` | Both EN–KN code-switched claims detected as `mixed` and accurately verified |

---

## 4. Required Next Steps to Clear Research Gates (G4, G5, G6)

1. Recruit at least 2 independent bilingual (English + Kannada) human annotators per claim to populate `bilingual_500_annotation_template.csv` across unseen events and publishers, and compute Cohen's κ inter-annotator agreement.
2. Freeze the TruthLens 2.3 pipeline and run `python experiments/evaluate_bilingual_benchmark.py` once 500 event-disjoint human annotations exist.
3. Evaluate neural deepfake detection only after acquiring licensed FaceForensics++/DFDC data and validated model weights.
4. Benchmark emotion estimation on human-labeled English & Kannada broadcast emotion datasets.
