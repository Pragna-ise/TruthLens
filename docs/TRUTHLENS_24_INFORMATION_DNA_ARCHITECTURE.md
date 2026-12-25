# TruthLens 2.4 — Information DNA Architecture (Story Origin Tracing & Provenance Intelligence)

**Modules:**
- Service: `backend/app/services/information_dna_service.py`
- API Router: `backend/app/api/v1/endpoints/dna.py` (`/api/v1/dna/*`)
- Frontend Page: `frontend/src/pages/InformationDnaPage.jsx` (`/information-dna`)
- Shared Persistence Schema: `narrative_investigations` (`mode='information_dna'`), `narrative_events`, `narrative_articles`, `narrative_claims`, `narrative_relationships`, `narrative_timeline_events` (Alembic `0004_v24_narrative_and_dna.py`)
- Cross-Feature Bridge: `POST /api/v1/dna/from-narrative/{narrative_id}` + 1-click **"Trace Origin in Information DNA"** button in `NarrativeIntelligencePage.jsx`

---

## 1. Core Engines & Integrity Rules

```mermaid
flowchart TD
  IN["Inputs: URLs / Live News IDs / Pasted Articles / Bridge from Narrative ID"] --> ING["Shared Bounded Ingestion + Wire Agency, Quote & Primary Doc Extraction"]
  ING --> PRIM["Primary Source Tracer (Official Releases, Circulars, Court Orders, Fact-Checks)"]
  ING --> DEP["8-Class Information Dependency Classifier + Cross-Lingual Guard"]
  DEP --> ORIG["Story Origin Discovery (confirmed_original_source vs earliest_discovered_report vs ORIGIN_NOT_ESTABLISHED)"]
  DEP --> IND["Evidence Independence Analyzer (Exact Traceable Counts Only — Zero Unvalidated Scores)"]
  ORIG --> GRAPH["Interactive Information DNA Provenance Graph (Clickable Nodes + Labeled Directed Edges)"]
  ORIG --> TL["Propagation Timeline (original_published vs last_updated vs retrieval_time)"]
```

---

## 2. Exact 8-Class Dependency Taxonomy

Every evaluated source pair is classified transparently with supporting quotes, agency tags, primary document links, or 4-gram shingle overlap:
1. `directly_cited_source`
2. `explicit_news_agency_attribution`
3. `shared_primary_document`
4. `likely_syndication`
5. `strong_textual_similarity`
6. `possible_shared_source`
7. `independent_reporting`
8. `relationship_unknown`

---

## 3. Non-Negotiable Provenance Safeguards

- **Origin Honesty:** Only labels `confirmed_original_source` when the earliest verified timestamp belongs to an official primary document / wire origin or a source directly cited by downstream reports with zero undated ambiguities. Secondary reports with earlier timestamps are labeled `earliest_discovered_report`. Missing or tied timestamps return `ORIGIN_NOT_ESTABLISHED`.
- **No Search-Order Chronology:** Publication order is NEVER inferred from API input or search result order.
- **Cross-Lingual Non-Assumption:** EN–KN similarity without explicit citation is labeled `possible_cross_lingual_similarity` (never assuming Kannada was translated from English).
- **No Unvalidated Independence Score:** Reports exact traceable counts (`articles_retrieved`, `distinct_publishers`, `identifiable_original_sources`, `independent_primary_references`, `suspected_syndicated_reports`, `independent_reporting_pairs`, `unresolved_relationships`) and surfaces an explicit `amplification_warning` whenever multiple publishers trace to a single syndicated lineage.
