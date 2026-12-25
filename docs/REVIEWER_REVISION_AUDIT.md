# TruthLens (NarrativeFlux) — Reviewer Revision Audit & Implementation Map

**Document Version:** 1.0.0  
**Generated Date:** 2026-10-07  
**Scope:** Pre-implementation architectural audit and gap analysis mapping all peer-review requirements to the existing codebase.  
**Core Directive:** Preserve working functionality, do not fabricate results or dataset statistics, and map out versioned reviewer-revision experiments before code execution.

---

## 1. Executive Summary & Repository Topology

The repository represents an end-to-end multimodal and cross-lingual broadcast media auditing platform across English (national) and Kannada (regional) television channels.

### 1.1 Repository Architecture Inventory

| Subsystem | Directory / Key Modules | Primary Responsibilities & Technologies |
| :--- | :--- | :--- |
| **Backend API** | `backend/app/` (`main.py`, `router.py`, `endpoints/`, `services/`, `models/`) | FastAPI service (21 REST endpoints) managing live auditing, forensics telemetry, affective intent computing, dual-authority arbitration, and database schemas. |
| **Frontend Web App** | `frontend/src/` (`pages/`, `components/visualizers/`, `services/api.js`, `utils/`) | React 19 + Vite + Tailwind CSS interface featuring Live Broadcast Auditing, Cognitive Split Simulator, 6-Hour Epidemic Contagion Simulator, and Bilingual Voice Rebuttal generators. |
| **Model Code & Weights** | `src/training/`, `models/` (`claim_verifier/`, `framing_classifier/`, `sentence_embedder/`) | PyTorch custom heads (`ClaimInteractionHead`, `FramingAdapterHead`, `EmbeddingProjectionHead`) on `paraphrase-multilingual-MiniLM-L12-v2` backbones. |
| **Data & Annotations** | `data/` (`dataset_manifest.csv`, `labeled/`, `transcripts/`, `ocr_chyron/`, `factcheck_ground_truth/`) | 72 broadcast clips, 66 expert-annotated claim pairs, 72 multi-field framing records, 180 cross-lingual pairs, 72 OCR JSONs, 72 speech transcripts, and 93 ground truth records. |
| **Inference Engines** | `src/inference/` (`claim_verification.py`, `framing_infer.py`, `embedder_infer.py`) | Offline and runtime inference pipelines for evidence matching, cross-lingual story alignment, and explainability enrichment. |
| **Graph & Contagion** | `src/graph/`, `src/clustering/` (`contagion_analyzer.py`, `bias_calculator.py`, `graph_builder.py`) | Neo4j knowledge graph scripts, chronological story cascade modeling, and channel bias index aggregation. |
| **Preprocessing & Vision** | `src/preprocessing/` (`visual_tracker.py`, `ocr_engine.py`, `chyron_cropper.py`, `transcriber.py`) | HSV skin-pixel camera shot classifier, PaddleOCR/EasyOCR lower-third text extraction, Whisper-Large-v3 / IndicWhisper audio transcription. |
| **Validation & Benchmarks**| `src/validation/` (`mbfc_validator.py`, `ablation_and_baselines.py`) | External MBFC rank correlation validation, preliminary simulation suite, and baseline documentation. |

---

## 2. Reviewer Requirements Audit & Implementation Map

Below is the exhaustive mapping of every peer-review requirement, detailing existing implementation, existing evidence/results, missing work, required code modifications, new scripts, and annotation needs.

```
+=============================================================================================================+
|                                    REVIEWER REQUIREMENTS AUDIT MATRIX                                       |
+=============================================================================================================+
| Req ID | Requirement Description            | Existing Status       | Script / Module Target                |
+--------+------------------------------------+-----------------------+---------------------------------------+
| P0-1   | Framing Classifier Evaluation      | Partially Implemented | experiments/evaluate_framing.py       |
| P0-2   | Cognitive Split Human Validation   | Completely Missing    | experiments/csi_human_validation.py   |
| P0-3   | Strong XLM-R-Large NLI Baseline    | Partially Implemented | experiments/baselines/xlmr_large.py   |
| P0-4   | Hard-Negative Retrieval Evaluation | Partially Implemented | experiments/retrieval/hard_negatives. |
| P0-5   | EN vs KN Error Stratification      | Partially Implemented | outputs/language_stratification.csv   |
| P0-6   | Camera Proxy: HSV vs Face Detector | Partially Implemented | experiments/camera_proxy_comparison.py|
| P1-7   | CSI Robustness & Error Propagation | Completely Missing    | experiments/csi_robustness.py         |
| P1-8   | UTI Calibration & Sensitivity      | Partially Implemented | experiments/uti_sensitivity.py        |
| P1-9   | R0 Calibration as Rumor Risk Proxy | Partially Implemented | experiments/r0_calibration.py         |
| P1-10  | Hawkes Process Robustness Analysis | Partially Implemented | experiments/hawkes_robustness.py      |
| P1-11  | Dense Retrieval + Cross Reranking  | Partially Implemented | experiments/retrieval/reranking.py    |
| P1-12  | Evidence Corpus Statistics Audit   | Partially Implemented | outputs/evidence_corpus_stats.json    |
| P1-13  | Temporal Evidence Leakage Filter   | Completely Missing    | backend/app/services/triage_service.py|
| P2-14  | Explainable Evidence Packages      | Partially Implemented | backend/app/models/audit_schema.py    |
| P2-15  | Human-in-the-Loop Confidence UI    | Partially Implemented | frontend/src/components/              |
| P2-16  | Skin-Tone / Lighting Robustness    | Completely Missing    | experiments/fairness_visual_check.py  |
| P2-17  | Reproducibility & Config Specs     | Partially Implemented | configs/, docs/REPRODUCIBILITY.md     |
+=============================================================================================================+
```

---

### Priority 0: Critical Experiments (P0)

#### P0-1: Framing Classifier Evaluation
* **Reviewer Requirement:** Evaluate actual implemented prediction heads (Event Type, Blame Target, Sympathy Target) on Accuracy, Macro-F1, Weighted-F1, per-class F1, and confusion matrices. Run overall, English-only, and Kannada-only evaluations. Do not convert qualitative Entman annotations into un-implemented neural heads.
* **Existing Implementation:** `src/training/train_framing_classifier.py` trains `FramingAdapterHead` with 3 heads: `event_type` (10 classes), `blame_target` (17 classes), `sympathy_target` (14 classes).
* **Existing Evidence / Results:** `models/metrics/framing_*_classification_metrics.json` records 5-fold CV metrics (Event: Acc 36.1%, Macro-F1 0.350; Blame: Acc 29.2%, Macro-F1 0.193; Sympathy: Acc 34.7%, Macro-F1 0.240).
* **Missing Work:** Standalone evaluation script; per-class F1 CSV export; language-stratified breakdown (EN vs KN); confusion matrix plots generated from held-out cross-validation predictions.
* **Files Needing Modification:** None (preserve existing model).
* **New Files / Scripts Required:**
  - `experiments/evaluate_framing.py`
  - `outputs/framing_metrics.json`
  - `outputs/framing_per_class.csv`
  - `outputs/figures/framing_confusion_event.png`
  - `outputs/figures/framing_confusion_blame.png`
  - `outputs/figures/framing_confusion_sympathy.png`
* **Data / Annotations Required:** Uses existing `data/labeled/framing_labels.csv` (72 clips). No new annotations needed.

#### P0-2: Cognitive Split Index (CSI) Human Validation
* **Reviewer Requirement:** Human validation of the operational CSI metric:
  $$\text{CSI} = 0.65 \times \text{ChyronAggression} + 0.35 \times (100 - \text{SpeechCalmness})$$
  Target 100–150 segments (or all available clips) with 3–5 annotator ratings (scale 1–5 for Speech-Chyron Inconsistency, Chyron Aggression, Speech Calmness). Calculate inter-annotator agreement, Pearson/Spearman correlation, MAE, bootstrap 95% CI. Explicitly define CSI as an operational measure of cross-modal editorial divergence, not a psychologically proven viewer-confusion construct.
* **Existing Implementation:** Formula implemented in `backend/app/services/affective_service.py`, `frontend/src/utils/customNewsStore.js`, and `frontend/src/components/visualizers/CognitiveSplitSimulator.jsx`.
* **Existing Evidence / Results:** Heuristic scores demonstrated in UI and documentation; no empirical human annotation study previously conducted.
* **Missing Work:** Human annotation protocol/guidelines; annotation CSV schema; scoring pipeline; statistical correlation and bootstrap evaluation script.
* **Files Needing Modification:** None (formula preserved).
* **New Files / Scripts Required:**
  - `experiments/csi_human_validation.py`
  - `data/annotations/csi_human_validation_template.csv`
  - `outputs/csi_human_validation.csv`
  - `outputs/csi_human_validation_results.json`
  - `outputs/figures/csi_human_vs_automated.png`
* **Data / Annotations Required:** Requires human annotation protocol and structured multi-annotator ratings over the 72 broadcast clips.

#### P0-3: Strong XLM-R-Large NLI Baseline
* **Reviewer Requirement:** Implement an empirical XLM-RoBERTa-large cross-encoder (`[CLAIM] [SEP] [EVIDENCE]`) predicting Supported, Contradicted, Unverifiable on the identical dataset and evaluation protocol (5-fold CV). Report Accuracy, Macro-F1, per-class metrics, latency, and parameter count, comparing honestly against mBERT, XLM-R, LaBSE, mSimCSE, and TruthLens.
* **Existing Implementation:** TruthLens `ClaimInteractionHead` uses frozen `paraphrase-multilingual-MiniLM-L12-v2` (384-D) in `src/training/train_claim_verifier.py`.
* **Existing Evidence / Results:** MiniLM CV metrics in `models/metrics/claim_verifier_classification_metrics.json`. Comparative numbers documented in `src/validation/ablation_and_baselines.py`.
* **Missing Work:** Runnable training and evaluation script instantiating `cross-encoder/nli-deberta-v3-large` or `xlm-roberta-large` on the exact 66 claim-evidence pairs with latency and parameter measurements.
* **Files Needing Modification:** None (preserve existing verifier).
* **New Files / Scripts Required:**
  - `experiments/baselines/xlmr_large_crossencoder.py`
  - `outputs/baselines/xlmr_large_results.json`
  - `outputs/baselines/comparison_table.csv`
* **Data / Annotations Required:** Uses existing `data/labeled/claim_verification_pairs.csv` (66 pairs).

#### P0-4: Hard-Negative Retrieval Evaluation
* **Reviewer Requirement:** Rigorous evaluation over diverse negative categories: (A) Same-event negatives, (B) Paraphrastic negatives, (C) Near-duplicate negatives, (D) Cross-lingual negatives, (E) BM25 lexical negatives, (F) Random negatives. Report Recall@1, Recall@5, Recall@10, and MRR per category without generating synthetic evidence.
* **Existing Implementation:** 1,500 candidate pool evaluation implemented analytically in `ablation_and_baselines.py`; pairwise story matching in `story_matching_pairs.csv`.
* **Existing Evidence / Results:** High aggregate retrieval scores reported, but lacking breakdown across the 6 specific hard-negative taxonomies.
* **Missing Work:** Dataset mining script extracting real hard negatives from `factcheck_ground_truth/` and `dataset_manifest.csv`; benchmark evaluator producing per-category metrics.
* **Files Needing Modification:** None.
* **New Files / Scripts Required:**
  - `experiments/retrieval/hard_negative_evaluation.py`
  - `outputs/retrieval/hard_negative_results.csv`
  - `outputs/retrieval/hard_negative_results.json`
  - `outputs/figures/retrieval_performance_by_negative_type.png`
* **Data / Annotations Required:** Mined directly from existing 93 ground-truth records and 72 clip pairs.

#### P0-5: English vs. Kannada Error Stratification
* **Reviewer Requirement:** Full evaluation stratified by language (English vs. Kannada) across ASR WER, OCR CER, NLI Accuracy/F1, retrieval Recall@1/MRR, framing, $D_{\text{chyron}}$, CSI, and UTI. Analyze error correlations without claiming false equivalence.
* **Existing Implementation:** Separate transcripts in `data/transcripts/en/` and `data/transcripts/kn/`; OCR outputs in `data/ocr_chyron/`.
* **Existing Evidence / Results:** ASR comparisons in `docs/asr_comparison.md`; simulated language splits in `ablation_and_baselines.py`.
* **Missing Work:** Script computing empirical language-stratified metric table with statistical differences and correlation between transcription degradation and downstream errors.
* **Files Needing Modification:** None.
* **New Files / Scripts Required:**
  - `experiments/language_stratification_analysis.py`
  - `outputs/language_stratification.csv`
  - `outputs/figures/language_stratification.png`
* **Data / Annotations Required:** Uses existing English (36) and Kannada (36) clips.

#### P0-6: Camera Shot Proxy Comparison (HSV vs. Face/Person Detector)
* **Reviewer Requirement:** Compare existing Method A (HSV skin-pixel segmentation) against Method B (standard Haar Cascade / DNN / YOLO face/person detector) and Method C (shot-boundary detection). Evaluate accuracy, precision, recall, F1, false positives, and lighting robustness. Keep HSV available as fallback.
* **Existing Implementation:** `src/preprocessing/visual_tracker.py` implements HSV skin-pixel segmentation (`cv2.cvtColor`, range `[0, 20, 70]` to `[25, 255, 255]`).
* **Existing Evidence / Results:** Extracted frame ratios in `data/extracted/`.
* **Missing Work:** Implementation of Method B (Haar Cascade / OpenCV DNN face detector) side-by-side with Method A on actual sampled frames; ground truth shot annotation; metric comparison table.
* **Files Needing Modification:** `src/preprocessing/visual_tracker.py` (add optional detector mode while preserving HSV default).
* **New Files / Scripts Required:**
  - `experiments/camera_proxy_comparison.py`
  - `outputs/camera_proxy_comparison.csv`
  - `outputs/figures/camera_proxy_comparison.png`
* **Data / Annotations Required:** Frame annotations across sampled broadcast frames in `data/extracted/`.

---

### Priority 1: Rigor, Sensitivity & Corpus Audits (P1)

#### P1-7: CSI Robustness & Upstream Error Propagation
* **Reviewer Requirement:** Measure downstream impact of ASR word errors and OCR character errors on $D_{\text{chyron}}$ and CSI across Clean, Actual ASR/OCR, and Controlled Noise conditions.
* **Existing Implementation:** Conceptually discussed in documentation.
* **Existing Evidence / Results:** Analytical sensitivity curves in `ablation_and_baselines.py`.
* **Missing Work:** Empirical error injection and propagation experiment measuring delta CSI and delta $D_{\text{chyron}}$.
* **New Files / Scripts Required:** `experiments/csi_robustness.py`, `outputs/csi_robustness_results.json`.

#### P1-8: UTI Calibration and Weight Sensitivity
* **Reviewer Requirement:** Sensitivity analysis of UTI formula across configurations (40/35/25, 30/40/30, 50/25/25, 25/50/25, equal) against human urgency annotations. Report Pearson, Spearman, MAE, and bootstrap CIs.
* **Existing Implementation:** Formula in `backend/app/services/affective_service.py`.
* **Existing Evidence / Results:** Analytical regression weights in `ablation_and_baselines.py`.
* **Missing Work:** Standalone script executing grid sweep on empirical prosody data.
* **New Files / Scripts Required:** `experiments/uti_sensitivity.py`, `outputs/uti_sensitivity_results.json`, `outputs/figures/uti_sensitivity.png`.

#### P1-9: R0 Rumor-Contagion Calibration as Risk Proxy
* **Reviewer Requirement:** Reframe $R_0$ strictly as a model-derived rumor-contagion risk proxy. Validate against human rapid-rumor propagation risk ratings (scale 1–5).
* **Existing Implementation:** Formula in `EpidemicContagionSimulator.jsx` and `Complete_Project_Documentation.md`.
* **Existing Evidence / Results:** Simulated 6-hour trajectories.
* **Missing Work:** Empirical correlation analysis between model $R_0$ and human risk ratings with confidence intervals.
* **New Files / Scripts Required:** `experiments/r0_calibration.py`, `outputs/r0_calibration_results.json`.

#### P1-10: Hawkes Process Robustness Analysis
* **Reviewer Requirement:** Document kernel parameters ($\beta$), exogenous decay ($\delta$), estimation method, number of events. Add timestamp permutation test (shuffling dispatch timestamps), bootstrap CIs, and goodness-of-fit diagnostics.
* **Existing Implementation:** Story sequence cascades in `src/clustering/contagion_analyzer.py`.
* **Existing Evidence / Results:** Lead-lag hours in `data/processed/contagion_analysis.json`.
* **Missing Work:** Timestamp permutation test, bootstrap stability estimation, and residuals analysis script.
* **New Files / Scripts Required:** `experiments/hawkes_robustness.py`, `outputs/hawkes_robustness_results.json`, `outputs/figures/hawkes_permutation.png`.

#### P1-11: Dense Retrieval + Cross-Encoder Reranking
* **Reviewer Requirement:** Implement optional 2-stage retrieval: Dense Bi-Encoder -> Top-20 -> Cross-Encoder Reranker. Compare against BM25, MiniLM, LaBSE, mSimCSE.
* **Existing Implementation:** Sequential lookup in `src/inference/claim_verification.py`.
* **Existing Evidence / Results:** Baseline numbers in `ablation_and_baselines.py`.
* **Missing Work:** Modular reranking evaluation script comparing all 6 configurations on the actual claim query set.
* **New Files / Scripts Required:** `experiments/retrieval/dense_reranking_evaluation.py`, `outputs/retrieval/reranking_comparison.csv`.

#### P1-12: Evidence Corpus Statistics Audit
* **Reviewer Requirement:** Audit actual Tier 1A (Statutory) and Tier 1B (IFCN/Wire) evidence stores. Count documents, sources, passages, languages, date ranges, and relation counts without fabricating numbers.
* **Existing Implementation:** Data stored in `data/factcheck_ground_truth/`.
* **Missing Work:** Automated audit script generating exact verifiable statistical tables.
* **New Files / Scripts Required:** `experiments/audit_evidence_corpus.py`, `outputs/evidence_corpus_statistics.json`, `outputs/evidence_corpus_statistics.csv`.

#### P1-13: Temporal Evidence Leakage Protection
* **Reviewer Requirement:** Implement evidence timestamp filtering for prospective verification ($T_{\text{evidence}} \le T_{\text{claim}}$). Record excluded documents and add configuration flag `TEMPORAL_EVIDENCE_FILTER=true`.
* **Existing Implementation:** Timestamps present in manifests and fact-check dockets, but filtering not enforced in verification loop.
* **Files Needing Modification:** `backend/app/services/triage_service.py`, `src/inference/claim_verification.py`.
* **New Files / Scripts Required:** `experiments/retrieval/temporal_leakage_test.py`, `outputs/retrieval/temporal_leakage_results.json`.

---

### Priority 2: UI, Safety, & Reproducibility (P2)

#### P2-14: Explainable Evidence Packages
* **Reviewer Requirement:** Structured JSON output for verified claims including claim, verdict, confidence, passage, source, tier, publication date, URL, relation, and `human_review_required`.
* **Existing Implementation:** Partial dictionary in `triage_service.py`.
* **Files Needing Modification:** `backend/app/models/audit_schema.py`, `backend/app/services/triage_service.py`.

#### P2-15: Human-in-the-Loop Confidence UI
* **Reviewer Requirement:** Replace binary true/false badges with confidence-calibrated indicators (`HIGH CONFIDENCE`, `MEDIUM CONFIDENCE`, `LOW CONFIDENCE`) and explicit `"Human review recommended"` advisory.
* **Existing Implementation:** Threat tiers exist; explicit three-tier confidence badge system needs integration.
* **Files Needing Modification:** `frontend/src/components/visualizers/`, `frontend/src/pages/LiveAuditPage.jsx`.

#### P2-16: Skin-Tone / Lighting Visual Robustness Check
* **Reviewer Requirement:** Evaluate whether HSV skin-pixel detection varies across visual lighting conditions (normal, low, studio lighting, exposed arms) using real project frames.
* **New Files / Scripts Required:** `experiments/fairness_visual_check.py`, `outputs/fairness_visual_results.json`.

#### P2-17: Reproducibility & Environment Documentation
* **Reviewer Requirement:** Standardize configuration directory, execution scripts, dataset hashes, and generate `docs/REPRODUCIBILITY.md`.
* **New Files / Scripts Required:** `configs/reviewer_experiments/`, `docs/REPRODUCIBILITY.md`.

---

## 3. Directory Preparation Roadmap

To prepare for Phase 2 execution without modifying working production files, the following directory structure is planned:

```
truthlens/
├── configs/
│   └── reviewer_experiments/          <- Reproducible YAML/JSON experiment parameter configs
├── experiments/
│   ├── baselines/                     <- XLM-R Large cross-encoder & encoder baselines
│   ├── retrieval/                     <- Hard-negative & dense reranking evaluators
│   ├── csi_human_validation.py        <- CSI human vs automated correlation suite
│   ├── evaluate_framing.py            <- Framing multi-head stratification & per-class F1
│   ├── camera_proxy_comparison.py     <- HSV vs Haar/DNN face detector comparison
│   ├── language_stratification.py     <- English vs Kannada comprehensive audit
│   ├── uti_sensitivity.py             <- Acoustic urgency weight sensitivity
│   ├── hawkes_robustness.py           <- Permutation & bootstrap point process analysis
│   └── audit_evidence_corpus.py       <- Verifiable factual ground truth counter
├── outputs/
│   ├── figures/                       <- Publication-grade PNG charts
│   ├── baselines/                     <- Baseline comparison CSVs and metrics
│   ├── retrieval/                     <- Hard negative and reranking metrics
│   └── reviewer_revision/             <- Intermediate logs and execution artifacts
└── docs/
    ├── REVIEWER_REVISION_AUDIT.md     <- (This Document)
    ├── REVIEWER_RESPONSE_RESULTS.md   <- Final comprehensive rebuttal report
    └── REPRODUCIBILITY.md             <- Step-by-step reproduction guide
```

---

## 4. Verification Check: No Disruption of Existing Functionality

1. **FastAPI Backend:** The existing FastAPI server (`backend/app/main.py`) and all 21 REST endpoints remain untouched during the audit.
2. **React Frontend:** The existing UI pages and interactive visualizers remain operational.
3. **Existing Model Checkpoints:** All `.pt` model weights in `models/` remain unmodified.
4. **Existing Metrics:** Existing benchmark figures in `models/metrics/` remain intact; new experimental outputs will be written cleanly to `outputs/`.
