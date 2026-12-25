# TruthLens 2.0 Innovation Implementation Report

**Date:** 2026-12-23  
**Stage:** Stage 8 — Three Distinctive Research Features

---

## Innovation 1: Evidence Conflict Graph (`conflict_graph_service.py`)

- **Implementation:** Genuine `networkx.DiGraph` constructed per investigation in `backend/app/services/conflict_graph_service.py`.
- **Node Types:** `claim`, `evidence`, `source` (publisher), `organization`, `location`, `event`, `person`.
- **Edge Types:** `SUPPORTS`, `CONTRADICTS`, `ADDS_CONTEXT`, `OUTDATED_FOR`, `PUBLISHED_BY`, `CITES_SAME_ORIGIN`, `MENTIONS`.
- **Value Guard:** Exposes `has_meaningful_graph: bool` so the frontend renders the interactive graph visualization **only** when at least one relevant evidence passage is linked — never rendering empty or decorative fake graphs.
- **Lineage Transparency:** Explicitly links duplicated/syndicated evidence passages via `CITES_SAME_ORIGIN` edges and surfaces `evidence_conflict_detected` whenever both supporting and contradicting evidence exist.

---

## Innovation 2: Cross-Lingual Claim Consistency (`cross_lingual_service.py`)

- **Implementation:** `backend/app/services/cross_lingual_service.py` + `POST /api/v1/compare` + dedicated frontend **News Comparison** view.
- **Capabilities:** Compares English and Kannada (or same-language) news claims/passages across:
  1. Normalized numerical quantities (including Kannada digits `೦-೯` -> `0-9`).
  2. Dates and years.
  3. Canonicalized entities across English and Kannada scripts (glossary + phonetic transliteration).
  4. Universal/scope quantifiers (`all`, `100%`, `ಎಲ್ಲಾ`, `ಸಂಪೂರ್ಣ`).
  5. Polarity / negation inversion (`no`, `not`, `ಇಲ್ಲ`, `ಸುಳ್ಳು`).
  6. Optional neural multilingual cosine similarity when PyTorch is available.
- **Editorial Honesty Rule:** Outputs 4 distinct statuses: `CONSISTENT`, `CONTEXTUAL_OR_EDITORIAL_DIFFERENCE`, `FACTUAL_DISCREPANCY_DETECTED`, `DIFFERENT_TOPICS`. Translation phrasing or editorial emphasis differences are explicitly separated from factual/numerical/polarity contradictions.

---

## Innovation 3: Evidence Sufficiency & Abstention (`verification_service.py`)

- **Implementation:** `VerificationService._assess_sufficiency()` evaluates 7 explicit dimensions before permitting a definitive verdict:
  1. `evidence_quantity`
  2. `top_relevance` (rerank score)
  3. `independent_source_count` (post-lineage deduplication)
  4. `source_quality_score`
  5. `temporal_validity_ratio`
  6. `contradiction_level`
  7. `language_coverage` (`direct_same_language`, `cross_lingual_bridged_en`, `partial`, `none`)
- **Abstention Behavior:** When no passage passes the relevance threshold, or top relevance < `0.28`, or passages are purely tangential background, TruthLens sets `abstained: true`, records human-readable `abstention_reasons`, outputs `INSUFFICIENT_EVIDENCE`, and sets `calibrated_probability_available: false` — never fabricating a probability of truth.
