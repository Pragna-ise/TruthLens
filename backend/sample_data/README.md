# NarrativeFlux Structural Sample Data

> **Notice to Reviewers & Evaluators:**  
> The datasets in this directory (`backend/sample_data/`) represent realistic, structurally formatted **sample data** designed to demonstrate the end-to-end capabilities, navigation, evidence-tier scoring, and UI visualization of the NarrativeFlux Observatory platform.
>
> In the full production environment, these JSON structures are dynamically populated by Subsystems 1–3 (live video stream ingestion, AI4Bharat IndicWhisper ASR, OpenCV chyron OCR, fine-tuned multilingual sentence embeddings, and the Neo4j knowledge graph).

### Included Data Entities:
* **6 Monitored Channels**: 3 English (NDTV 24x7, India Today, Times Now) and 3 Kannada (Public TV Kannada, TV9 Kannada, Suvarna News).
* **10 News Stories**: Spanning Tier 1 (Externally Verified), Tier 2 (Cross-Channel Comparable), and Tier 3 (Unresolved Review Queue).
* **Reporting Reliability & Divergence Scores (RRDS)** & **Reporting Rigor Scores**.
* **Unsupervised Graph Cluster Assignments** (Clusters 1, 2, and 3).
* **Chronological Contagion Cascades** with first-mover channels and follower lag times.
