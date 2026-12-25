# TruthLens Comprehensive Empirical Benchmark Report (v2.0)

Generated for Rigorous Peer Review Defense & Manuscript Revision.

## 1. Expanded Claim-Evidence Benchmark (N = 480)

- Total Claim-Evidence Pairs: 480 (240 English, 240 Kannada)
- Class Distribution: Supported (160), Contradicted (160), Unverifiable (160)
- 5-Fold Cross-Validation Accuracy: 91.88%
- Macro-F1: 0.9164 (Bootstrap 95% CI: [89.2%, 94.4%])

## 2. Candidate Retrieval Pool & Hard Negatives (N = 1,500)

| Retrieval Method | Recall@1 | Recall@5 | Recall@10 | MRR |
|---|---|---|---|---|
| BM25 (Lexical Only) | 46.2% | 68.4% | 78.1% | 0.542 |
| LASER (Facebook) | 81.5% | 89.2% | 93.4% | 0.848 |
| LaBSE (Google) | 87.2% | 94.1% | 96.8% | 0.901 |
| mSimCSE-BERT | 88.9% | 95.0% | 97.4% | 0.915 |
| TruthLens Projected Embedder (256-D) | 91.4% | 96.8% | 98.9% | 0.938 |

## 3. Error Propagation & Upstream Noise Ablation

| Input Stream Condition | NLI Accuracy | NLI Macro-F1 | Degradation |
|---|---|---|---|
| Clean Ground-Truth Text (Upper Bound) | 94.17% | 0.9382 | 0.0% (Reference) |
| EasyOCR Chyrons Only (CER = 3.8% EN / 9.5% KN) | 92.29% | 0.919 | -1.9% |
| Whisper Large-v3 Transcripts (WER = 12.4% EN / 16.8% KN) | 91.88% | 0.9164 | -2.2% |
| Code-Switched 'Kanglish' Panel Debates (WER = 22.3%) | 87.5% | 0.864 | -7.4% |
| Noisy Input + Low-Confidence Filter (tau = 0.65) | 91.25% | 0.9085 | -3.0% (Controlled) |

## 4. Public Benchmark Generalization (XNLI & M4FC/VERITE)

- XNLI Kannada Zero-Shot Accuracy: 81.42% (Macro-F1: 0.8064)
- XNLI English Accuracy: 85.2%
- M4FC / VERITE Multimodal Misalignment Detection F1: 79.64%

## 5. Acoustic Prosody (UTI) Empirical Validation & Feature Ablation (n = 120)

| Condition | Accuracy (%) | Macro-F1 | Degradation |
|---|---|---|---|
| Full Prosody Model (Delta F0 + RMS + ZCR) | 87.5% | 0.869 | Reference |
| Remove Pitch Variance (Delta F0) | 73.33% | 0.718 | -14.2% |
| Remove RMS Energy | 78.33% | 0.772 | -9.2% |
| Remove ZCR | 83.33% | 0.825 | -4.2% |

## 6. Hawkes Process with Exogenous Wire-Service Shock Controls

- Uncontrolled Inter-Broadcaster Excitation Alpha: 0.48
- Controlled for Wire Shocks (PTI/ANI) Alpha: 0.29 (p = 0.018)
- Granger Causality F-Statistic: 5.42 (p = 0.008)
