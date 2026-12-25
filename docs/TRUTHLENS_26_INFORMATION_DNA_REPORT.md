# TruthLens 2.6 — Information DNA Provenance & Independence Report

**Primary Modules:** `backend/app/services/information_dna_service.py`, `backend/app/services/article_provenance_utils.py`, `backend/app/services/db_only_verification_service.py`, `backend/app/api/v1/endpoints/dna.py`

---

## 1. Story Origin Tracing & Tighter Integration into DB-Only Verification

TruthLens 2.6 retains Information DNA completely decoupled from the retired Narrative Evolution Intelligence module and strengthens its integration directly into `DatabaseOnlyVerificationService`:

1. **Direct Pair-Dependency Classification (`classify_pair_dependency`):** Evaluates both `(target, candidate)` and `(candidate_i, candidate_j)` pairs using the exact 8 transparent provenance classes:
   - `directly_cited_source`
   - `explicit_news_agency_attribution`
   - `shared_primary_document`
   - `likely_syndication`
   - `strong_textual_similarity`
   - `possible_shared_source`
   - `independent_reporting`
   - `relationship_unknown`
2. **Union-Find Reporting-Path Clustering (`_cluster_independent_paths`):** Combines Information DNA pairwise dependencies with parent-organization normalization (`The Hindu` / `The Hindu Business` / `The Hindu Technology` -> `The Hindu Group`) so multiple feeds or syndicated copies from the same lineage collapse into **one reporting path** (`independent_reporting_paths_count`).
3. **Attribution Extraction Repair:** Fixed case-sensitivity bug in `extract_citations_and_docs()` (`flags=re.IGNORECASE`), ensuring sentences beginning with `"According to ..."` or `"Per ..."` accurately populate `attributed_sources` for citation-graph linking and conflicting-quotation detection.

---

## 2. Preserved Integrity Guarantees

- **Non-Fabricated Timestamps:** Never invents missing `published_at` timestamps and never infers chronological origin from search result ordering or retrieval timestamps (`ORIGIN_NOT_ESTABLISHED` when timestamps are absent or tied).
- **Earliest Discovered != Confirmed Original:** Explicitly distinguishes `earliest_discovered_report` from `confirmed_original_source` (verified live in Browser UAT Step 3 on `DNA-20261225124617-E9B0CF`).
- **Cross-Lingual Non-Assumption:** Never assumes a Kannada article was translated from English merely from lexical similarity without explicit citation.
- **Zero Unvalidated Numeric Scores:** Reports exact traceable counts (`articles_retrieved`, `distinct_publishers`, `identifiable_original_sources`, `suspected_syndicated_reports`, `independent_reporting_paths_count`).

---

## 3. Known Provenance Limitations

- Provenance traces reflect only articles currently retrieved or stored in TruthLens (`live_news_items` / supplied URLs); unretrieved print editions, private wire feeds, or earlier archived drafts cannot be observed.
- Rewritten syndicated articles that omit explicit agency tags (`PTI`/`ANI`/`IANS`) and drop below `0.35` 4-gram shingle overlap may still be classified as `possible_shared_source` or `relationship_unknown`.
