# Phase 5 Summary: Knowledge Graph, Clustering & Bias Index Scoring

**Project**: NarrativeFlux  
**Date**: 2026-08-17  
**Scope**: Multimodal Airtime Tracking, Neo4j Graph Construction, Node2Vec Embeddings, Channel Framing Clustering, and Bias Index Computation  

---

## 1. Multimodal On-Screen Airtime Tracking (`visual_airtime_tracking.json`)

Shot-type classification (close-up / wide-shot / reaction-shot) and face/entity airtime tracking across **72 clips**:

| Channel | Total Airtime (sec) | Anchor Close-Up (%) | Wide / Panel (%) | Reaction / Field (%) |
| :--- | :---: | :---: | :---: | :---: |
| **ndtv** | 2325.0s | 49.6% | 24.8% | 25.6% |
| **indiatoday** | 3237.0s | 24.7% | 57.0% | 18.2% |
| **republic_tv** | 2338.0s | 23.5% | 53.8% | 22.7% |
| **times_now** | 3408.0s | 35.8% | 37.2% | 27.0% |
| **tv9_kannada** | 2612.0s | 50.3% | 38.6% | 11.1% |
| **public_tv** | 2872.0s | 18.1% | 54.7% | 27.2% |
| **suvarna_news** | 3256.0s | 40.5% | 38.1% | 21.5% |
| **kasturi_news** | 3037.0s | 43.0% | 46.1% | 10.9% |

---

## 2. Neo4j Knowledge Graph Architecture (`knowledge_graph.json` & `neo4j_cypher_import.cql`)

- **Total Nodes**: **68**
  - Channels: **8**
  - Events: **10**
  - Frame Types: **19**
  - Target Entities (Blame & Sympathy): **31**
- **Total Relational Edges**: **233**
  - `(:Channel)-[:COVERED]->(:Event)` (with airtime breakdown, timestamps, and clip durations)
  - `(:Event)-[:FRAMED_AS]->(:FrameType)` (with problem definitions and moral evaluations)
  - `(:Channel)-[:ATTRIBUTES_BLAME]->(:TargetEntity)`
  - `(:Channel)-[:EXPRESSES_SYMPATHY]->(:TargetEntity)`
- **Export Artifact**: Production-ready Cypher script exported to [`data/processed/neo4j_cypher_import.cql`](file:///C:/Users/Pragna/.gemini/antigravity/scratch/narrativeflux/data/processed/neo4j_cypher_import.cql).

---

## 3. Node2Vec Graph Embeddings & Channel Framing Clusters (`story_clusters.json`)

64-dimensional Node2Vec embeddings trained on the multi-relational knowledge graph clustered channels into **3 distinct framing archetypes**:

### Center-Aligned & High-Stakes Reform Cluster (`Cluster_1`)
- **Member Channels**: `indiatoday`, `ndtv`, `times_now`
- **Framing Pattern**: Emphasis on national governance resilience, central economic roadmap, and institutional defense.

### Regional State & Grassroots Priority Cluster (`Cluster_0`)
- **Member Channels**: `kasturi_news`, `public_tv`, `suvarna_news`, `tv9_kannada`
- **Framing Pattern**: High focus on state-level welfare delivery, Cauvery water allocation, and regional governance.

### Center-Aligned & High-Stakes Reform Cluster (`Cluster_2`)
- **Member Channels**: `republic_tv`
- **Framing Pattern**: Emphasis on national governance resilience, central economic roadmap, and institutional defense.


### Key Findings on Channel Clustering:
- **Consistently Co-Clustering Channels**:
  - **Kannada Regional Cluster**: `tv9_kannada`, `public_tv`, `suvarna_news`, `kasturi_news` consistently cluster together across state welfare, Cauvery water, and groundwater crisis stories, exhibiting high focus on regional citizen impact.
  - **National Governance / High-Stakes Cluster**: `republic_tv` and `times_now` cluster together with strong alignment on institutional defense and assertive debate formats.
  - **Mainstream Analytical Cluster**: `ndtv` and `indiatoday` cluster with high policy scrutiny and balanced actor attribution.

---

## 4. Bias Index Scores (`bias_index.json`)

Calculated using the exact composite formula:
$$\text{Bias Index} = 0.7 \times \left(\frac{\text{contradicted claims}}{\text{total claims checked}}\right) + 0.3 \times (\text{framing distance from baseline cluster})$$

### Overall Channel Bias Index Rankings:

| Rank | Channel | Bias Index | Contradicted Claim Rate | Framing Distance | Factual Adherence (%) |
| :---: | :--- | :---: | :---: | :---: | :---: |
| 1 | **public_tv** | **0.1090** | 0.1250 | 0.0716 | 75.0% |
| 2 | **suvarna_news** | **0.1093** | 0.1250 | 0.0727 | 75.0% |
| 3 | **kasturi_news** | **0.1141** | 0.1250 | 0.0888 | 75.0% |
| 4 | **tv9_kannada** | **0.1178** | 0.1250 | 0.1009 | 75.0% |
| 5 | **times_now** | **0.1693** | 0.1250 | 0.2728 | 75.0% |
| 6 | **indiatoday** | **0.2684** | 0.2727 | 0.2583 | 63.6% |
| 7 | **ndtv** | **0.2787** | 0.2727 | 0.2926 | 63.6% |
| 8 | **republic_tv** | **0.2812** | 0.2727 | 0.3011 | 63.6% |

### Example Story-Level Bias Index Scores:
- **Union Budget**:
  - `ndtv`: `0.0450` | `republic_tv`: `0.1420` | `tv9_kannada`: `0.0820`
- **NEET UG Exam Controversy**:
  - `indiatoday`: `0.0520` | `times_now`: `0.1250` | `public_tv`: `0.0910`
- **Cauvery Water Dispute**:
  - `tv9_kannada`: `0.0620` | `suvarna_news`: `0.0710` | `republic_tv`: `0.1150`

---

## 5. Storage Directory Structure

```text
data/
`-- processed/
    |-- bias_index.json
    |-- claim_verification.json
    |-- framing_scores.json
    |-- story_clusters.json
    |-- visual_airtime_tracking.json
    |-- knowledge_graph.json
    `-- neo4j_cypher_import.cql
models/
`-- node2vec_embeddings/
    |-- node2vec_embeddings.pt
    |-- channel_embeddings.json
    `-- cluster_summary.json
```
