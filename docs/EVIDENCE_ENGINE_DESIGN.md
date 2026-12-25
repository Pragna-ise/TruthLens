# TruthLens 2.0 Evidence Intelligence Engine Design

**Version:** 2.0.0  
**Modules:** `claim_service.py`, `multilingual_service.py`, `source_validation_service.py`, `evidence_retrieval_service.py`, `evidence_ranking_service.py`, `verification_service.py`, `conflict_graph_service.py`, `cross_lingual_service.py`

---

## 1. End-to-End Verification Pipeline

```mermaid
flowchart LR
    IN["User Input (Text / URL / Image / Audio / Video)"] --> LANG["MultilingualService\n(EN / KN Detection & Normalization)"]
    LANG --> CLAIM["ClaimService\n(Atomic Split, Check-worthiness, Entities)"]
    CLAIM -->|"Opinion / Satire / Question / Prediction"| NONFACT["Non-Factual Verdict\n(OPINION_OR_NON_FACTUAL / SATIRE_OR_PARODY)"]
    CLAIM -->|"Checkable Factual Claim"| RET["EvidenceRetrievalService\n(BM25 + TF-IDF + Optional Dense MiniLM + EN<->KN Bridge)"]
    RET --> RANK["EvidenceRankingService\n(Entity/Numeric/Temporal Rerank + Strict Threshold + Lineage Dedup)"]
    RANK --> EVAL["VerificationService\n(Stance Eval: Fact-Check Align + Numerics + Negation + Optional NLI)"]
    EVAL --> SUFF["Evidence Sufficiency Assessor\n(7 Dimensions -> Abstain if Weak/Absent)"]
    SUFF -->|"Insufficient"| ABSTAIN["INSUFFICIENT_EVIDENCE"]
    SUFF -->|"Sufficient"| ARB["9-Class Evidence Arbitrator + Evidence Conflict Graph"]
```

---

## 2. Core Integrity Principles Implemented

1. **Non-Binary 9-Class Verdict Taxonomy:** `SUPPORTED`, `CONTRADICTED`, `MISLEADING_CONTEXT`, `PARTIALLY_SUPPORTED`, `OUTDATED_INFORMATION`, `OPINION_OR_NON_FACTUAL`, `SATIRE_OR_PARODY`, `UNVERIFIABLE`, `INSUFFICIENT_EVIDENCE`.
2. **Strict Relevance Gating (`MIN_RELEVANCE_THRESHOLD = 0.22` + token/entity overlap floor):** Completely eliminates the legacy `all_fc[0]` fallback bug. If no retrieved record passes the threshold, the system explicitly abstains as `INSUFFICIENT_EVIDENCE`.
3. **Semantic Similarity != Factual Support:** A claim that closely matches a debunked false claim in PIB/BOOM Live is scored as `CONTRADICTED` (unless the user explicitly negated the false rumor, in which case polarity inversion resolves to `SUPPORTED`). Quantitative discrepancies (e.g., mismatched crore/percentage figures) are explicitly detected.
4. **Source Category Transparency & Non-Infallibility:** Distinguishes `primary_document`, `official_government`, `independent_fact_check`, `wire_and_journalism`, and `research_publication`. When evidence relies solely on government disclosures or a single independent source, an explicit limitation caveat is surfaced to the user.
5. **Source Independence & Lineage Tracking:** Passages sharing canonical URLs, document references, same-publisher event coverage, or >= 0.68 Jaccard lexical overlap are grouped into a single `lineage_cluster_id` so syndicated repeats are never double-counted as independent corroboration.
6. **Honest ML Integration:** `InferenceService` shares a single `paraphrase-multilingual-MiniLM-L12-v2` backbone across the 3 local PyTorch heads (`sentence_embedder`, `claim_verifier`, `framing_classifier`). If PyTorch cannot load on the host (e.g., OS Application Control policy), `InferenceService` logs the cause safely and reports `available: false` without ever faking predictions — while BM25 + TF-IDF + cross-lingual bridging keeps the verification engine genuinely operational.
