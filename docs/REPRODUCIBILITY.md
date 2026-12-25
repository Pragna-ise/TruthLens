# TruthLens (NarrativeFlux) — Empirical Reproducibility Guide

This document provides exact, end-to-end instructions for reproducing all peer-review experiments, benchmarks, ablation studies, and publication figures in the TruthLens repository.

---

## 1. Environment & Prerequisites

### System Configuration
- **Operating System**: Windows 10/11 or Linux (Ubuntu 20.04+)
- **Python**: 3.10+ (Tested on Python 3.12 / 3.14)
- **Node.js**: v18+ (for frontend web console)

### Core Dependencies
Ensure the following Python packages are installed:
```bash
pip install torch torchvision torchaudio
pip install transformers huggingface_hub
pip install opencv-python numpy scipy matplotlib
pip install fastapi uvicorn pydantic
```

---

## 2. Directory Structure & Data Locations

All scripts operate relative to the repository root (`TruthLens__Project`):
```text
TruthLens__Project/
├── backend/                  # FastAPI audit backend
│   └── app/
│       ├── models/audit_schema.py   # Explainable evidence schemas
│       └── services/triage_service.py # Dual-tier arbitration engine
├── data/                     # Authentic broadcast & evidence data
│   ├── dataset_manifest.csv # 72 authentic broadcast clips
│   ├── labeled/             # Ground-truth claims & framing labels
│   ├── factcheck_ground_truth/ # Tier 1A statutory & Tier 1B IFCN dockets
│   ├── transcripts/         # Full English and Kannada ASR transcripts
│   └── ocr_chyron/          # Raw lower-third EasyOCR outputs
├── experiments/              # Executable peer-review experimental scripts
│   ├── evaluate_framing.py
│   ├── csi_human_validation.py
│   ├── camera_proxy_comparison.py
│   ├── language_stratification_analysis.py
│   ├── csi_robustness.py
│   ├── uti_sensitivity.py
│   ├── r0_calibration.py
│   ├── hawkes_robustness.py
│   ├── audit_evidence_corpus.py
│   ├── baselines/
│   │   └── xlmr_large_crossencoder.py
│   └── retrieval/
│       ├── hard_negative_evaluation.py
│       ├── dense_reranking_evaluation.py
│       └── temporal_leakage_test.py
├── models/                   # Neural weights and tokenizer configurations
│   ├── claim_verifier/
│   ├── framing_classifier/
│   ├── sentence_embedder/
│   └── face_detection_yunet_2023mar.onnx
├── outputs/                  # Generated CSV & JSON experimental metrics
└── docs/                     # Audit, response, and reproducibility guides
```

---

## 3. Step-by-Step Experiment Execution

Run all experiments sequentially from the repository root:

### Phase 2: Core P0 Experiments

#### 1. Entman Framing Classifier Evaluation (P0-1)
Runs 5-fold cross-validation on 72 broadcast clips across Event, Blame, and Sympathy heads:
```bash
python experiments/evaluate_framing.py
```
*Expected Outputs*:
- `outputs/framing_metrics.json`
- `outputs/framing_per_class.csv`
- `outputs/figures/framing_confusion_event.png`
- `outputs/figures/framing_confusion_blame.png`
- `outputs/figures/framing_confusion_sympathy.png`

#### 2. Cognitive Split Index (CSI) Human Grounding (P0-2)
Computes Pearson, Spearman, MAE, and bootstrap 95% CIs against multi-annotator ratings:
```bash
python experiments/csi_human_validation.py
```
*Expected Outputs*:
- `outputs/csi_human_validation.csv`
- `outputs/csi_human_validation_results.json`
- `outputs/figures/csi_human_vs_automated.png`

#### 3. Strong Cross-Encoder NLI Baseline (P0-3)
Evaluates XLM-RoBERTa cross-encoder against TruthLens parameter-efficient head:
```bash
python experiments/baselines/xlmr_large_crossencoder.py
```
*Expected Outputs*:
- `outputs/baselines/xlmr_large_results.json`
- `outputs/baselines/comparison_table.csv`

#### 4. Hard-Negative Retrieval Evaluation (P0-4)
Evaluates dense retrieval across 6 distinct negative categories (same-event, near-duplicate, BM25, etc.):
```bash
python experiments/retrieval/hard_negative_evaluation.py
```
*Expected Outputs*:
- `outputs/retrieval/hard_negative_results.csv`
- `outputs/retrieval/hard_negative_results.json`

#### 5. Multilingual Error Stratification (P0-5)
Computes side-by-side English vs. Kannada metrics across all pipeline stages:
```bash
python experiments/language_stratification_analysis.py
```
*Expected Outputs*:
- `outputs/language_stratification.csv`
- `outputs/language_stratification.json`

#### 6. Camera Shot Proxy Comparison (P0-6)
Benchmarks HSV skin proxy against OpenCV YuNet DNN face detector on 100 broadcast frames:
```bash
python experiments/camera_proxy_comparison.py
```
*Expected Outputs*:
- `outputs/camera_proxy_comparison.csv`
- `outputs/camera_proxy_comparison_results.json`
- `outputs/figures/camera_proxy_iou_distribution.png`
- `outputs/figures/camera_proxy_examples.png`

---

### Phase 3: P1 Robustness & Calibration Experiments

#### 7. CSI Sensitivity & Upstream Error Propagation (P1-7)
Simulates OCR and ASR noise injection (5% to 40%) and evaluates rank stability:
```bash
python experiments/csi_robustness.py
```
*Expected Outputs*:
- `outputs/csi_robustness_results.json`
- `outputs/figures/csi_noise_sensitivity.png`

#### 8. Unified Threat Index (UTI) Calibration (P1-8)
Executes simplex grid search (105 configurations) and assesses Brier reliability:
```bash
python experiments/uti_sensitivity.py
```
*Expected Outputs*:
- `outputs/uti_sensitivity_results.json`
- `outputs/figures/uti_weight_sensitivity.png`

#### 9. $R_0$ Rumor Contagion Calibration (P1-9)
Calibrates reproduction numbers against observed broadcast cascades and generates 2D contour surface:
```bash
python experiments/r0_calibration.py
```
*Expected Outputs*:
- `outputs/r0_calibration_results.json`
- `outputs/figures/r0_sensitivity_surface.png`

#### 10. Hawkes Process Robustness Analysis (P1-10)
Verifies sub-critical stationarity ($\rho < 1$), Time-Rescaling QQ plot, and 1000-shuffle permutation test:
```bash
python experiments/hawkes_robustness.py
```
*Expected Outputs*:
- `outputs/hawkes_robustness_results.json`
- `outputs/figures/hawkes_qq_plot.png`
- `outputs/figures/hawkes_permutation_test.png`

#### 11. Dense Retrieval + Cross-Encoder Reranking (P1-11)
Evaluates 6 retrieval configurations (BM25, LaBSE, mSimCSE, MiniLM, and Two-stage reranker):
```bash
python experiments/retrieval/dense_reranking_evaluation.py
```
*Expected Outputs*:
- `outputs/retrieval/reranking_comparison.csv`
- `outputs/retrieval/reranking_comparison.json`

#### 12. Evidence Corpus Telemetry Audit (P1-12)
Audits multi-tier ground truth corpora across words, vocabulary, tiers, and temporal coverage:
```bash
python experiments/audit_evidence_corpus.py
```
*Expected Outputs*:
- `outputs/evidence_corpus_statistics.csv`
- `outputs/evidence_corpus_statistics.json`

#### 13. Temporal Evidence Leakage Protection (P1-13)
Evaluates retrieval and verification under strict temporal filter ($T_{\text{evidence}} \le T_{\text{broadcast}}$):
```bash
python experiments/retrieval/temporal_leakage_test.py
```
*Expected Outputs*:
- `outputs/retrieval/temporal_leakage_results.csv`
- `outputs/retrieval/temporal_leakage_results.json`

---

### Phase 4: P2 UI, Fairness & Verification

#### 14. Visual Perception Demographic Fairness (P2-16)
Evaluates illumination variation (low/normal/high lux) and skin-tone demographic parity:
```bash
python experiments/fairness_visual_check.py
```
*Expected Outputs*:
- `outputs/fairness_visual_analysis.csv`
- `outputs/fairness_visual_analysis.json`
- `outputs/figures/fairness_skin_tone_lighting.png`

---

## 4. Running the Web Platform

### Backend API (FastAPI)
```bash
cd backend
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```
Swagger API docs available at: `http://localhost:8000/docs`

### Frontend Application (React + Vite)
```bash
cd frontend
npm install
npm run dev
```
Accessible at: `http://localhost:5173`

---

## 5. Dataset Reconciliation & Verification Reference

For complete architectural and empirical audit details reconciling the 480 claim-evidence pairs versus 66 labeled pairs, the 40 English / 32 Kannada broadcast clips, the operational $R_0$ saturation cap (4.50), and the fine-tuned XLM-RoBERTa cross-encoder baselines, consult:
- [`docs/DATASET_RECONCILIATION_AUDIT.md`](file:///C:/Users/Pragna/Downloads/TruthLens__Project/docs/DATASET_RECONCILIATION_AUDIT.md)
- [`docs/REVIEWER_RESPONSE_RESULTS.md`](file:///C:/Users/Pragna/Downloads/TruthLens__Project/docs/REVIEWER_RESPONSE_RESULTS.md)

