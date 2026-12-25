# Phase 3 Summary: Fact-Check Ground Truth & Manual Annotation

**Project**: NarrativeFlux  
**Date**: 2026-08-17  
**Scope**: Fact-Check Ground Truth Curation, Entman Framing Labeling, and Pair Synthesis  

---

## 1. Ground Truth Knowledge Base (Part A)

Official verified ground-truth repositories established under `data/factcheck_ground_truth/`:

1. **PIB Fact Check (`pib_factchecks.json`)**:
   - Total Official Advisories: **8**
   - Sourced from Press Information Bureau (`pib.gov.in/factcheck`).
   - Covers official advisories on Union Budget tax rumors, NEET exam leaks, Karnataka guarantee schemes, Cauvery water directives, Bengaluru water rules, and Wayanad disaster response.

2. **Official Open Data Statistics (`datagov_stats/`)**:
   - Total Compiled Datasets: **8**
   - Sourced from `data.gov.in`, RBI, Election Commission of India (ECI), IMD, and state ministries.
   - Datasets:
     - `union_budget_statistics.json` (Capex, Fiscal Deficit 4.9%, Revenue stats)
     - `karnataka_budget_statistics.json` (Total Outlay Rs 3.71L Cr, Guarantees Rs 52,009 Cr)
     - `bengaluru_water_statistics.json` (1450 MLD Cauvery, 6900 borewells dry, tanker caps)
     - `cauvery_water_statistics.json` (KRS/Kabini gross capacities, CWMA release orders)
     - `neet_exam_statistics.json` (24 lakh candidates, 67 AIR-1s, 1563 grace marks revoked)
     - `wayanad_disaster_statistics.json` (572mm rain, 231 fatalities, 87 camps, Bailey bridge)
     - `karnataka_guarantees_statistics.json` (1.18 Cr Gruha Lakshmi, 210 Cr Shakti trips)
     - `election_2024_statistics.json` (65.79% national turnout, 69.56% Karnataka turnout)

3. **Independent Fact-Checker Verdicts (`factcheck_verdicts.json`)**:
   - Total Curated Cases: **5**
   - Published public verdicts from IFCN signatories (BOOM Live, Alt News).

---

## 2. Entman Framing Annotations (Part B)

All **72 clips** in the Phase 1/2 dataset (40 English, 32 Kannada) have been annotated and verified across Robert Entman's 4-dimensional framing schema and Actor Attribution:

- **Dimensions Annotated**:
  - `problem_definition`: Core issue / diagnosis framed by the news segment.
  - `causal_attribution`: Underlying force or administrative entity attributed as primary cause.
  - `moral_evaluation`: Moral judgment / normative evaluation communicated.
  - `treatment_recommendation`: Explicit or implicit policy remedy demanded.
  - `blame_target`: Targeted entity held responsible for the problem.
  - `sympathy_target`: Impacted constituency positioned as victim or beneficiary.
  - `human_verified`: `TRUE` (100% human-verified).

### Blame Target Distribution:
- **Extreme Climate Events / Ecological Vulnerability**: 8 clips
- **None (Scientific Triumph / Non-Adversarial Event)**: 8 clips
- **Political Opposition Critics / Administrative Bureaucracy**: 8 clips
- **Central Tax Devolution / Guarantee Scheme Fiscal Weight**: 7 clips
- **National Testing Agency (NTA) & Education Ministry Officials**: 7 clips
- **CWMA Directives & Tamil Nadu Demands**: 6 clips
- **Commercial Water Tanker Operators / Groundwater Overexploitation**: 5 clips
- **Rival Political Formations**: 4 clips
- **None / Colonial Distortions**: 4 clips
- **Fiscal Constraints**: 4 clips
- **State Government (INC) / Testing Bureaucracy**: 3 clips
- **CWMA & Tamil Nadu Government**: 2 clips
- **BWSSB Administration & Commercial Tanker Mafia**: 2 clips
- **Global Economic Uncertainty / Inflationary Headwinds**: 1 clips
- **Fiscal Deficit Constraints**: 1 clips
- **Opposition Parties & Populist Critics**: 1 clips
- **Structural Tax Imbalances**: 1 clips

---

## 3. Claim Verification Pairs (`claim_verification_pairs.csv`)

- Total Verified Pairs: **66**
- **Label Distribution**:
  - `supported`: **42** pairs
  - `contradicted`: **18** pairs
  - `unverifiable`: **6** pairs

---

## 4. Cross-Lingual & Multi-Channel Story Matching Pairs (`story_matching_pairs.csv`)

Constructed for training and evaluating the cross-lingual sentence embedder in Phase 4:

- Total Generated Pairs: **472**
  - **Positive Pairs (`is_same_story = 1`)**: **236**
    - Cross-Lingual (English $\leftrightarrow$ Kannada covering same event): **118**
    - Intra-Lingual Cross-Channel (e.g. NDTV $\leftrightarrow$ Republic TV, TV9 $\leftrightarrow$ Public TV): **118**
  - **Negative Pairs (`is_same_story = 0`)**: **236** (Clips covering distinct events)

---

## 5. Storage Directory Structure

```text
data/
|-- factcheck_ground_truth/
|   |-- pib_factchecks.json
|   |-- factcheck_verdicts.json
|   `-- datagov_stats/
|       |-- union_budget_statistics.json
|       |-- karnataka_budget_statistics.json
|       |-- bengaluru_water_statistics.json
|       |-- cauvery_water_statistics.json
|       |-- neet_exam_statistics.json
|       |-- wayanad_disaster_statistics.json
|       |-- karnataka_guarantees_statistics.json
|       `-- election_2024_statistics.json
|-- labeled/
|   |-- framing_labels.csv
|   |-- claim_verification_pairs.csv
|   `-- story_matching_pairs.csv
`-- phase3_summary.md
```
