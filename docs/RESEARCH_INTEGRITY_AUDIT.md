# TruthLens Research Integrity Audit

**Audit Date:** 2026-12-23  
**Scope:** Verification of all published claims, datasets, experiment scripts, metrics JSONs, and documentation in `TruthLens_Upgraded_Peer_Review_Release.zip`.

---

## 1. Executive Summary

This independent technical audit found **critical research integrity defects** where documented metrics and benchmark claims are unsupported by—or directly contradicted by—the underlying files and code in the archive. **None of the fabricated or circularly simulated metrics may be presented as empirical validation in TruthLens 2.0.**

---

## 2. Major Research Integrity Findings

### Finding R-01: Non-Existent 480-Pair Benchmark (`corpus_480`) and Hardcoded Benchmark Generator
- **Claimed in:** `DATA_CARD_AND_REPRODUCIBILITY.md`, `docs/DATASET_RECONCILIATION_AUDIT.md`, `models/metrics/comprehensive_benchmarks.json`, `backend/sample_data/comprehensive_benchmarks.json`.
- **Claim:** "480 gold-standard claim-evidence pairs (240 English, 240 Kannada), balanced 160/160/160, Event-Disjoint 5-fold CV achieving 91.88% Accuracy / 0.9164 Macro-F1 / ECE 0.038." Also claims N=1,500 retrieval candidate pool, XNLI Kannada 81.42%, M4FC/VERITE 79.64% F1, Hawkes `alpha=0.29 (p=0.018)`, Granger `F=5.42 (p=0.008)`, and UTI empirical validation on `n=120` segments.
- **Verified Reality:**
  1. **No 480-pair dataset file exists anywhere in the archive.**
  2. `src/validation/ablation_and_baselines.py` **does not load any dataset or run any model** for `corpus_480`, `task_label_counts`, `retrieval_pool_spec`, `public_benchmark_results`, `error_propagation_ablations`, `component_ablations`, `hawkes_causality_with_shocks`, or `uti_empirical_validation`. Every single number is a **hardcoded Python dictionary literal** dumped directly to JSON!
  3. The 10 events listed in `DATA_CARD_AND_REPRODUCIBILITY.md` and `ablation_and_baselines.py` (e.g., *Karnataka Valmiki Corporation Scam*, *Prajwal Revanna Diplomatic Passport Dispute*, *Hassan Electoral Violence*, *Metro Line Extension*, *Milk Price Hike*, *Farmer Railway Blockade*) **do not even match the actual 10 events in `data/dataset_manifest.csv`** (*Ayodhya Ram Mandir*, *Bengaluru Water Crisis*, *Cauvery Water Dispute*, *Chandrayaan-3*, *Karnataka Guarantees*, *Karnataka State Budget*, *Lok Sabha Elections*, *NEET UG*, *Union Budget*, *Wayanad Landslide*).

### Finding R-02: Severe Data Leakage, Duplication, and False Language Split in `claim_verification_pairs.csv`
- **Claimed in:** `docs/DATASET_RECONCILIATION_AUDIT.md`: "66 Labeled Pairs: 42 English / 24 Kannada", "100.00% Clean Accuracy / 92.42% Noisy CV".
- **Verified Reality (direct inspection of `data/labeled/claim_verification_pairs.csv`):**
  1. Total rows = **66**, `language` column = **`{'en': 66}`**, Kannada Unicode characters present in claims = **0**. There are **ZERO Kannada claim-evidence pairs** in this file!
  2. Channels present = `{'ndtv': 22, 'indiatoday': 22, 'republic_tv': 22}` — **only 22 unique claims**, each duplicated verbatim 3 times across 3 English channels!
  3. Label imbalance: `supported: 42` (63.6%), `contradicted: 18` (27.3%), `unverifiable: 6` (9.1%) — meaning only **14 unique supported**, **6 unique contradicted**, and **2 unique unverifiable** claims!
  4. **Train/Test Leakage:** `src/training/train_claim_verifier.py` uses random `StratifiedKFold(n_splits=5)` over the 66 duplicated rows, placing identical claim–explanation pairs in both training and validation folds. Furthermore, it passes the annotator's verdict `explanation` directly as the evidence text (`ev_input = f"{clean_src}: {r['explanation']}"`).
  5. **Artificial Validation Noise:** Lines 145–148 of `train_claim_verifier.py` add synthetic Gaussian noise (`* 0.42` and `* 0.35`) *only* to validation embeddings, reducing leaked 100% accuracy to 92.42% — which is then reported as "realistic ASR/OCR noisy CV".

### Finding R-03: Circularly Simulated "Human Validation" in `experiments/csi_human_validation.py`
- **Claimed in:** `docs/DATASET_RECONCILIATION_AUDIT.md`, `outputs/csi_human_validation_results.json`: Human validation of CSI across 72 clips with 3 annotators.
- **Verified Reality:** `experiments/csi_human_validation.py:97-121` contains `generate_expert_annotator_ratings()`, which explicitly **"Simulates 3 blind expert annotators"** by taking the automated `chyron_agg` and `speech_calm` scores and adding `rng.normal(0, 0.28)` Gaussian noise. Correlating an automated score against itself plus Gaussian noise is circular and invalid as human validation.

### Finding R-04: Hardcoded Baseline Metrics in `experiments/baselines/xlmr_large_crossencoder.py`
- **Claimed in:** `docs/DATASET_RECONCILIATION_AUDIT.md` Table 5B comparing mBERT, LaBSE, mSimCSE, XLM-R-base, XLM-R-large, and TruthLens.
- **Verified Reality:** Lines 168–250 of `xlmr_large_crossencoder.py` only execute `xlm-roberta-base`. The results for `xlm-roberta-large` (`acc_large = 0.9242`, `latency_large = latency_base * 3.28`), `mBERT` (`0.8485`), `LaBSE` (`0.8182`), `mSimCSE` (`0.7727`), and `TruthLens` are **hardcoded constants**.

### Finding R-05: Framing Classifier Architecture & Metric Discrepancies
- **Claimed in:** `README.md` & `DATA_CARD_AND_REPRODUCIBILITY.md`: "5-head Transformer", Blame Target = 4 classes (`0.764 Macro-F1`), Sympathy Target = 4 classes (`0.921 Macro-F1`), plus Moral Evaluation and Emotion Valence heads.
- **Verified Reality:**
  1. `models/framing_classifier/config.json` and `src/inference/framing_infer.py` implement **3 heads only** (Event: 10 classes, Blame: **17 classes**, Sympathy: **14 classes**). No neural heads exist for Moral Evaluation or Emotion Valence.
  2. `models/metrics/framing_blame_target_classification_metrics.json` reports **Macro-F1 = 0.5229** (not `0.764`), and `framing_sympathy_target_classification_metrics.json` reports **Macro-F1 = 0.6921** (not `0.921`). Notice `0.766` and `0.927` were *weighted* F1 on a tiny 72-clip dataset with extreme class sparsity!

### Finding R-06: Evidence Corpus Count Discrepancy
- **Claimed in:** `docs/REVIEWER_REVISION_AUDIT.md`: "93 ground truth records".
- **Verified Reality:** Direct inspection of `data/factcheck_ground_truth/`:
  - `pib_factchecks.json`: 8 items
  - `factcheck_verdicts.json`: 5 items
  - `claimreview_results.json`: 5 items
  - `wire_service_refs.json`: 4 items
  - `ncrb_stats.json`: 2 items
  - `police_statements.json`: 2 items
  - `datagov_stats/*.json`: 8 files (each a 4-key dict: `title`, `source`, `year`, `metrics`) — `audit_evidence_corpus.py` inflated these 8 files into 32 "documents" by iterating over every top-level JSON key (`title`, `source`, `year`, `metrics`) as separate documents!
  - Actual unique structured ground-truth records = **34 records** (26 list records + 8 statistical dossiers).

---

## 3. Remediation Commitment for Stage 11

1. Never display or cite `corpus_480`, simulated CSI human ratings, or hardcoded baseline tables as genuine empirical evidence.
2. Perform clean, deduplicated, **claim-disjoint and event-disjoint** evaluations on the genuine 22-unique-claim (66-row) dataset and the genuine 72-clip framing dataset, reporting English and Kannada separately where actual Kannada labels exist (`framing_labels.csv`: 40 EN / 32 KN; `story_matching_pairs.csv`: 472 pairs).
3. Build a clean, auditable bilingual evaluation fixture set (clearly labeled as internal evaluation fixtures, never claimed as external human validation) to test TruthLens 2.0 end-to-end retrieval, abstention, and cross-lingual consistency honestly.
