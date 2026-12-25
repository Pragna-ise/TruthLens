# TruthLens 2.4 — Narrative Evolution Intelligence Evaluation

**Evaluation Script:** `experiments/evaluate_truthlens_24_narrative_and_dna.py`  
**Artifact Generated:** `outputs/v24_narrative_and_dna_eval.json` (2026-12-25)  
**Scope Disclosure:** All metrics below are measured on **manually verified synthetic controlled fixtures** separated strictly from live RSS news data. **Independent human usefulness evaluation is `PENDING EXTERNAL VALIDATION`.**

---

## 1. Controlled Empirical Metrics

| Capability Evaluated | Metric | Measured Result | Notes / Root-Cause Iteration |
|---|---|---|---|
| **Event Clustering** (4 positive same-event pairs, 3 negative keyword-trap pairs) | Precision / Recall / F1 | **1.00 / 1.00 / 1.00** (`TP=4, FP=0, FN=0`) | Initial run hit 1 FP (`0.80` precision) when two unrelated stories shared only `"Supreme Court"`. Adding a broad-institution guard eliminated the FP cleanly without harming recall. |
| **Numerical Discrepancy Detection** (2 direct discrepancies, 3 non-contradiction traps) | Precision / Recall / F1 | **1.00 / 1.00 / 1.00** (`TP=2, FP=0, FN=0`) | Correctly separated `FY 2023-24` vs `FY 2024-25` (`different_reporting_period`), EN/KN `11.11 lakh crore` equivalence, and explicit correction revisions (`updated_figure_revision`). |
| **False Contradiction Rate** | False contradictions / Non-contradiction traps | **0.00 (0 / 3)** | Zero false contradictions across reporting-period shifts, EN-KN equivalents, and revised figures. |
| **Claim Alignment & Evolution Suite** (`backend/tests/test_truthlens_v24.py`) | 20 Part-F scenarios | **20 / 20 passed** | Includes user cluster correction (`PATCH /clusters`), missing timestamps, duplicate URLs, wire syndication, and `403` cross-user isolation. |
| **Independent Human Usefulness Ratings** | Journalist / Fact-Checker study | **`PENDING EXTERNAL VALIDATION`** | No human annotators or external newsroom reviewers have evaluated the system yet. |

---

## 2. Known Limitations

1. **Controlled Fixture Size:** The automated suite validates deterministic correctness across 20 targeted engineering scenarios; large-scale real-world clustering precision/recall over noisy multi-week news corpora remains unmeasured until an external human-annotated event corpus is assembled.
2. **Implicit Paraphrases Without Shared Entities:** When neural embeddings (`MiniLM`) are unavailable (`ENABLE_ML_MODELS=false` or Windows WDAC blocks PyTorch), clustering relies on cross-lingual lexical expansion and entity overlap and may under-cluster heavily paraphrased reports lacking explicit entities.
3. **Currency Conversion:** Cross-currency numerical comparisons (e.g., USD vs INR) are intentionally left unnormalized (`unnormalized_different_units`) because live historical FX rate tables are not configured.
