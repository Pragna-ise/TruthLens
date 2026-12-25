# TruthLens 2.4 — Narrative Evolution Intelligence Architecture

**Modules:**
- Service: `backend/app/services/narrative_intelligence_service.py`
- API Router: `backend/app/api/v1/endpoints/narratives.py` (`/api/v1/narratives/*`)
- Frontend Page: `frontend/src/pages/NarrativeIntelligencePage.jsx` (`/narrative-intelligence`)
- Secondary Stability Explorer: `VerificationService.build_verdict_stability()` + `GET /api/v1/investigations/{id}/stability` + `frontend/src/components/InvestigationResultView.jsx`

---

## 1. Design Philosophy & Non-Negotiable Boundaries

Narrative Evolution Intelligence reconstructs how factual assertions about a real-world event change across publishers, languages (English and Kannada), and time.
- **No Global Publisher Bias Rating:** The module never declares an entire news outlet "trustworthy" or "fake." Disputed claims are handed off to the authoritative `verification_service` (preserving Evidence Sufficiency & Abstention).
- **Zero Duplication of Core Pipelines:** Reuses `evidence_retrieval_service.fetch_external_article` (SSRF-protected), `claim_service`, `multilingual_service`, `cross_lingual_service`, `live_news_service`, and `verification_service`.
- **No Fabricated Versions or Dates:** Missing publication timestamps are labeled `retrieval_only` (`report_missing_publication_timestamp`) and never invented. Correction/update events are emitted only when real `updated_at != published_at` or explicit correction wording is present.

---

## 2. Pipeline Architecture

```mermaid
flowchart LR
  IN["Inputs: URLs / Live News IDs / Pasted Articles (EN & KN)"] --> ING["Bounded Ingestion (<=25) + Duplicate & Agency Extraction"]
  ING --> CLU["Multi-Signal Event Clustering (Entities + Location + Date + Semantic) + User Correction"]
  CLU --> CLM["Structured Claim Extraction (Subject, Predicate, Quantity, Unit, Period, Modality)"]
  CLM --> CMP["Claim Evolution + Unit/Period Numerical Diff + EN/KN Cross-Lingual Check"]
  CMP --> DEP["Source Dependency & Syndication Graph (Wire / Primary Doc / Citation)"]
  CMP --> TL["Multi-Timestamp Narrative Change Timeline"]
  CMP --> GAP["Neutral Omission & Coverage-Gap Classifier"]
  CMP --> VER["Authoritative Verification Handoff (verification_service)"]
  DEP --> DB["Shared 6-Table Schema (Alembic 0004) + Owner-Enforced API"]
```

---

## 3. Shared Relational Data Model (`0004_v24_narrative_and_dna.py`)

Both Narrative Evolution Intelligence (`mode='narrative'`) and Information DNA (`mode='information_dna'`) persist cleanly to 6 portable SQLite + PostgreSQL tables:
1. `narrative_investigations` — owner-scoped (`user_id`), mode, title, summary, full JSON provenance payload.
2. `narrative_events` — event clusters (`canonical_entities_json`, `event_date_range`, `location`, `user_corrected`).
3. `narrative_articles` — ingested articles (`live_news_id` FK, `canonical_url`, `published_at`, `updated_at`, `retrieved_at`, `timestamp_provenance`, `source_type`, `agency_attribution`, `citations_json`, `quotes_json`).
4. `narrative_claims` — structured claims (`subject`, `predicate`, `object_text`, `quantity_value`, `quantity_unit`, `normalized_value`, `reporting_period`, `modality`, `original_sentence`, `evolution_status`, `verification_verdict`).
5. `narrative_relationships` — typed directed edges across `claim_evolution`, `source_dependency`, `cross_lingual`, and `primary_source` domains.
6. `narrative_timeline_events` — timestamped events separating `original_published`, `last_updated`, and `retrieval_time`.

---

## 4. Secondary Feature: Verdict Stability Explorer (Part D)

Integrated into `verification_service.py` (`build_verdict_stability`) and `GET /api/v1/investigations/{id}/stability` (owner-enforced):
- Classifies real evidence dependency posture (`multi_source_grounded`, `fragile_single_source`, `contested_conflicting_evidence`, `abstained_missing_evidence`, `non_factual_not_applicable`).
- Surfaces real supporting/contradicting passages, structural missing information, weakly supported assumptions (e.g., government-only or single-source dependency), and explicitly labeled `HYPOTHETICAL SCENARIO (NOT EVIDENCE)` revision triggers.
- Never outputs fabricated truth probabilities or acts as a probability simulator.
