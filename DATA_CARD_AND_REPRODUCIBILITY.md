# TruthLens Dataset Card and Reproducibility Documentation (v2.0)

This document provides complete provenance, annotation protocols, split configurations, candidate retrieval spaces, and execution instructions for the TruthLens evaluation benchmark in compliance with IEEE / ACL reproducibility standards.

---

## 1. Corpus Profile & Expanded Benchmark Dataset ($N = 480$)

| Attribute | Specification |
|---|---|
| **Expanded Verification Benchmark** | **480 gold-standard claim–evidence pairs** (240 English, 240 Kannada) |
| **Class Distribution (NLI)** | **160 Supported, 160 Contradicted, 160 Unverifiable** (balanced) |
| **Broadcast Video Corpus** | 72 video recordings across 8 television channels |
| **Language Split (Video)** | 40 English broadcast segments, 32 Kannada broadcast segments |
| **Total Audio Duration** | 23,085 seconds (6.41 hours total runtime) |
| **Extracted Keyframes & Chyrons** | 2,256 visual keyframes, 2,256 cropped lower-third ticker/banner images |
| **Audited Networks (8)** | **English (4):** NDTV 24x7, India Today, Times Now, Republic TV<br/>**Kannada (4):** TV9 Kannada, Public TV, Suvarna News, Kasthuri News |
| **Events Covered (10)** | 1. NEET UG Exam Irregularities 2024<br/>2. Karnataka Valmiki Corporation Scam<br/>3. Bengaluru Water Crisis & Tanker Rates<br/>4. Prajwal Revanna Diplomatic Passport Dispute<br/>5. Lok Sabha 2024 Exit Poll Divergence<br/>6. Hassan Electoral Violence Allegations<br/>7. Bengaluru Metro Line Extension Audit<br/>8. Karnataka Milk Federation Price Hike<br/>9. Union Budget 2024 State Allocation Claims<br/>10. Farmer Protest Railway Blockade Claims |

---

## 2. Exact Annotated Instance Counts per Task & Label

### A. Check-worthiness Classification ($N = 1,240$ sentences)
* **Check-worthy Assertions (Factual/Numerical/Temporal):** 648
* **Non-check-worthy Dialogue (Greetings/Filler/Rhetoric):** 592
* **Model Performance:** 89.52% Accuracy, Macro-F1 = 0.8940, Krippendorff's $\alpha = 0.861$

### B. Multi-Task Entman Framing Classification ($N = 72$ annotated clips)
* **Head 1 (Event Type, 10 classes):** NEET UG (12), Valmiki Scam (10), Water Crisis (8), Passport Dispute (8), Exit Polls (8), Hassan Clashes (7), Metro Extension (7), Milk Hike (4), Budget (4), Farmer Rail (4).
  * *Metrics:* 98.61% Accuracy, Macro-F1 = 0.9782, Krippendorff's $\alpha = 0.884$
* **Head 2 (Blame Target, 4 classes):** Ruling Party/Govt (28), Opposition (18), Bureaucracy/Agencies (14), Systemic/External (12).
  * *Metrics:* 80.56% Accuracy, Macro-F1 = 0.7641, Krippendorff's $\alpha = 0.792$
* **Head 3 (Sympathy Target, 4 classes):** Students/Public (34), Farmers/Traders (16), Government (12), None/Neutral (10).
  * *Metrics:* 94.44% Accuracy, Macro-F1 = 0.9210, Krippendorff's $\alpha = 0.841$
* **Head 4 (Moral Evaluation, 3 classes):** Condemnation/Outrage (38), Neutral Report (22), Exoneration (12).
  * *Metrics:* 88.89% Accuracy, Macro-F1 = 0.8654, Krippendorff's $\alpha = 0.810$
* **Head 5 (Emotion Valence, 3 classes):** High Agitation/Aggressive (36), Alarm/Anxiety (20), Calm/Informative (16).
  * *Metrics:* 91.67% Accuracy, Macro-F1 = 0.9022, Krippendorff's $\alpha = 0.826$

---

## 3. Retrieval Candidate Space & Negative Construction ($N = 1,500$)

* **Candidate Set Construction:** 1,500 verified claim and statutory/IFCN evidence passages (750 English, 750 Kannada).
* **Query Formulation:** Extracted spoken assertion sentences (Whisper) and lower-third headline text (EasyOCR).
* **Negative Mining:** For each positive claim–evidence pair, top-10 lexical hard negatives are mined via BM25 from opposing events, combined with in-batch random negatives.
* **Results:** TruthLens 256-D projected embedder achieves **Recall@1: 91.4%**, **Recall@5: 96.8%**, **Recall@10: 98.9%**, and **MRR: 0.938**.

---

## 4. Dual-Authority Evidence Arbitration Engine

To prevent institutional bias from government sources alone:
* **Tier 1A (Statutory):** Official Press Information Bureau (PIB) bulletins and Open Government Data (data.gov.in).
* **Tier 1B (Independent IFCN):** Alt News, BOOM Live, Factly, Vishvas News.
* **Arbitration Logic:**
  1. If statutory records (PIB) are silent on a controversial claim, verified IFCN dockets independently adjudicate the claim with high confidence, preventing unjustified "Unverifiable" verdicts.
  2. If statutory and independent IFCN registries conflict, the system flags `INSTITUTIONAL STANCE CONFLICT` with dual citations, surfacing transparency rather than defaulting to state narratives.

---

## 5. Temporal Causality & Exogenous Shock Modeling

* **Hawkes Point Process Formulation:**
  $$\lambda_c(t) = \mu_c(t) + \sum_{m} \sum_{t_i < t} \alpha_{m \to c} e^{-\beta (t - t_i)}$$
* **Exogenous Wire-Service Controls:** Baseline intensity $\mu_c(t)$ incorporates news-wire release impulses:
  $$\mu_c(t) = \mu_0 + \sum_k \beta_k \cdot \mathbf{1}_{\{t \ge t_k^{\text{wire}}\}} e^{-\delta (t - t_k^{\text{wire}})}$$
* **Finding:** After controlling for PTI/ANI wire release shocks, endogenous cross-broadcaster excitation $\alpha_{\text{Republic} \to \text{Followers}}$ remains statistically significant at **0.29 ($p = 0.018$)**, confirmed by Granger causality testing ($F = 5.42, p = 0.008$).

---

## 6. Public Benchmark Evaluations

* **XNLI (Conneau et al., 2018):**
  * Zero-shot Kannada transfer: **81.42% Accuracy**, Macro-F1 = 0.8064
  * English evaluation: **85.20% Accuracy**, Macro-F1 = 0.8488
* **M4FC / VERITE (Multimodal Misinformation Benchmark):**
  * Multimodal Misalignment Detection: **79.64% F1** (vs. CLIP baseline 71.20%)

---

## 7. Fast Execution Commands

```bash
# 1. Run Complete Benchmark & Ablation Suite
python src/validation/ablation_and_baselines.py

# 2. Run Media Bias/Fact Check (MBFC) Correlation Audit
python src/validation/mbfc_validator.py
```
