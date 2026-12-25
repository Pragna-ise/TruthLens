# TruthLens 2.4 — Information DNA Provenance Integrity Report

**Date:** 2026-12-25  
**Audited Components:** `information_dna_service.py`, `dna.py`, `InformationDnaPage.jsx`

---

## 1. Provenance Integrity Checklist Verification

| Provenance Rule | Enforced Behavior | Automated Verification |
|---|---|---|
| Never infer publication order from search result order | Chronological ordering uses `_parse_iso_dt(published_at)` exclusively; undated items are segregated under `timestamp_unavailable_unordered` and `direction_basis: undirected_missing_timestamp`. | `test_dna_s07_s08_s09_missing_tied_and_earliest_discovered_origin` |
| Never fabricate missing publication timestamps | Articles without `published_at` store `published_at = null` and `timestamp_provenance = "retrieval_only"`. | `test_dna_s07_s08_s09_missing_tied_and_earliest_discovered_origin` |
| Distinguish `earliest_discovered_report` from `confirmed_original_source` | Secondary news articles with earlier timestamps return `earliest_discovered_report` with explicit caveat; only verified primary documents or directly cited earliest sources with complete timestamps return `confirmed_original_source`. | `test_dna_s01_s02_s03` & `test_dna_s07_s08_s09` |
| Return `ORIGIN_NOT_ESTABLISHED` when timestamps are missing or tied | Both all-undated sets and tied earliest timestamps (<=60s without direct citation) return `ORIGIN_NOT_ESTABLISHED`. | `test_dna_s07_s08_s09` |
| Never assume Kannada was translated from English from similarity alone | Uncited EN–KN aligned pairs return `possible_cross_lingual_similarity`; only explicit citation/URL link returns `confirmed_cross_lingual_citation`. | `test_dna_s10_s11_s13` |
| Never equate distinct publisher count with independence | Reports exact traceable counts (`distinct_publishers` vs `identifiable_original_sources` vs `suspected_syndicated_reports`) and emits `amplification_warning`; explicitly omits any unvalidated numeric `independence_score`. | `test_dna_s04_s05_s06_s12` |
| Never expose private provenance traces across users | All `/api/v1/dna/*` GET/POST/bridge/export routes enforce owner check (`user_id == requester_id`, HTTP `403` otherwise). | `test_dna_s14_to_s20` |
