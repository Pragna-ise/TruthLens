# TruthLens 2.4 — Information DNA Evaluation Report

**Evaluation Script:** `experiments/evaluate_truthlens_24_narrative_and_dna.py`  
**Artifact Generated:** `outputs/v24_narrative_and_dna_eval.json` (2026-12-25)  
**Scope Disclosure:** All metrics below are measured on **manually verified synthetic controlled fixtures** separated strictly from live RSS news data. **Independent human evaluation is `PENDING EXTERNAL VALIDATION`.**

---

## 1. Controlled Evaluation Metrics

| Evaluation Dimension | Metric | Measured Result | Verification Source |
|---|---|---|---|
| **Story Origin Discovery** (`confirmed_original_source`, `earliest_discovered_report`, undated & tied `ORIGIN_NOT_ESTABLISHED`) | Classification Accuracy | **1.00 (4 / 4)** | `outputs/v24_narrative_and_dna_eval.json` |
| **Information Dependency Detection** (`directly_cited_source`, `explicit_news_agency_attribution`, `likely_syndication`, `independent_reporting`, `relationship_unknown`) | Precision / Recall / F1 | **1.00 / 1.00 / 1.00** (`TP=3, FP=0, FN=0`) | `outputs/v24_narrative_and_dna_eval.json` |
| **Syndication Detection Accuracy** (explicit PTI wire + unattributed verbatim shingle overlap) | Accuracy | **1.00 (2 / 2)** | `outputs/v24_narrative_and_dna_eval.json` |
| **False Dependency Rate** (independent reporting + unrelated keyword traps) | False Dependencies / Non-Dependent Pairs | **0.00 (0 / 2)** | `outputs/v24_narrative_and_dna_eval.json` |
| **Cross-Lingual Propagation Honesty** (EN–KN without citation -> `possible_cross_lingual_similarity`) | Pass / Fail | **PASSED (`true`)** | `outputs/v24_narrative_and_dna_eval.json` + `test_dna_s10_s11_s13` |
| **20-Scenario Integration Test Suite** (`backend/tests/test_truthlens_v24.py`) | Automated Scenarios | **20 / 20 passed** | Includes 1-click bridge from Narrative, sub-endpoints, `403` isolation, Markdown/JSON export. |
| **Independent Human Usefulness & Newsroom Audit** | External Evaluation | **`PENDING EXTERNAL VALIDATION`** | No external journalists or fact-checkers have evaluated Information DNA yet. |

---

## 2. Known Limitations

1. **Retrieval Completeness Boundary:** Information DNA can only inspect retrieved or user-submitted articles; paywalled wire feeds (e.g., direct PTI/ANI subscriber terminals) or earlier deleted posts outside the evidence set cannot be observed automatically.
2. **Paraphrased Unattributed Copying:** If an outlet completely rewrites a wire report without citing it, keeping zero 4-gram shingles and zero verbatim quotes, the engine conservatively classifies it as `possible_shared_source` or `independent_reporting` rather than guessing plagiarism.
3. **Missing HTTP/HTML Publication Metadata:** Articles fetched from web pages lacking standard publication metadata remain honestly marked `timestamp_provenance: retrieval_only` and are never assigned fabricated timestamps.
