# TruthLens 2.5 — Information DNA Provenance Integration Report (Part 5)

**Date:** 2026-12-25  
**Modules:** `backend/app/services/information_dna_service.py`, `backend/app/services/article_provenance_utils.py`, `backend/app/api/v1/endpoints/dna.py`, `frontend/src/pages/InformationDnaPage.jsx`

---

## 1. Narrative Decoupling & Direct Live News Integration

- Removed all imports from retired `narrative_intelligence_service.py` and `narratives.py`.
- Replaced `POST /api/v1/dna/from-narrative/{id}` with **`POST /api/v1/dna/from-news/{news_id}`**, which automatically discovers related articles stored in `live_news_items` and traces story origin, agency syndication, primary documents, cross-lingual EN/KN links, and independent corroboration.
- `classify_pair_dependency()` is now shared directly with `db_only_verification_service.py` to prevent syndicated wire copies from inflating independent corroboration counts.
- Retained 100% of Information DNA provenance safeguards:
  - Honest origin taxonomy: `confirmed_original_source`, `earliest_discovered_report`, `ORIGIN_NOT_ESTABLISHED`.
  - Exact 8-class dependency taxonomy (`directly_cited_source`, `explicit_news_agency_attribution`, `shared_primary_document`, `likely_syndication`, `strong_textual_similarity`, `possible_shared_source`, `independent_reporting`, `relationship_unknown`).
  - Cross-lingual non-assumption guard (`possible_cross_lingual_similarity` when uncited).
  - Traceable source counts only (zero unvalidated numeric independence scores).
  - Clickable interactive Provenance Network SVG and Markdown/JSON export.
