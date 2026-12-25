# TruthLens 2.6 — Real-World Database-Only Verification Engine Report

**Branch:** `feature/truthlens-2.6-evidence-reliability`  
**Primary Implementation:** `backend/app/services/db_only_verification_service.py`, `backend/app/services/article_provenance_utils.py`, `backend/app/api/v1/endpoints/news.py`

---

## 1. Strict Database-Only Verification Architecture

TruthLens 2.6 enforces strict separation between interactive ad-hoc investigations and automatic **Strict Database-Only Verification** of stored Live News articles:

- **Zero external web calls (`external_search_invoked: False`):** Never calls external search engines, Wikipedia, or external fact-check APIs during DB-only article verification.
- **Self-article & duplicate exclusion (`self_article_excluded: True`):** Excludes the target article ID, exact canonical URL duplicates, and near-verbatim copies (`4-gram shingle Jaccard >= 0.85`), recording excluded copies transparently in `excluded_duplicate_articles`.
- **Community report segregation (`community_reports_used_as_news_evidence: False`):** Unverified anonymous Community Signal submissions never enter the evidence pool for published news verdicts.
- **Exact 6 DB-only verdict classes preserved:**
  - `SUPPORTED BY DATABASE REPORTS`
  - `CONTRADICTED BY DATABASE REPORTS`
  - `MIXED DATABASE EVIDENCE`
  - `INSUFFICIENT DATABASE EVIDENCE`
  - `OPINION / NOT OBJECTIVELY VERIFIABLE`
  - `OUTDATED OR MISSING CONTEXT`
- **Exact abstention wording preserved:** `"No sufficient matching evidence found in the current TruthLens database."`

---

## 2. TruthLens 2.6 Upgrades Implemented

### 2.1 Structured Claim Extraction
Every extracted statement is enriched with structured fields rather than treating raw sentences uniformly:
- `subject`, `predicate`, `object`
- `named_entities` (`people`, `organizations`, `locations`, `events`)
- `dates` and `reporting_period` (e.g., `Q1 2025`, `FY 2024-25`, `2024`, `first 24 hours`)
- `quantities` (parsed numeric values, units, and normalized dimensions to prevent cross-unit false matches like `50 km` vs `Rs 50 crore`)
- `attributions` and `quoted_statements` (fixed case-insensitive attribution extraction bug in `article_provenance_utils.py` for sentences beginning with `"According to ..."`)
- `uncertainty_or_conditional_markers` and `universal_quantifiers`

### 2.2 Six-Class Discrepancy Taxonomy
Instead of labeling any numerical or textual difference as `CONTRADICTED`, the engine explicitly distinguishes:
1. `genuine_contradiction` — direct refutation/polarity reversal or material (`>5%`) numerical conflict on the same event, period, and measurement basis.
2. `updated_report` — later publication (`>=6h`) carrying explicit revision/update markers (`revised`, `updated`, `rose to`, `final count`, `ಪರಿಷ್ಕೃತ`) -> routes to `OUTDATED OR MISSING CONTEXT`.
3. `different_reporting_period` — mismatched reporting windows (`Q1 2025` vs `Q2 2025`, `FY 2023-24` vs `FY 2024-25`) -> routes to `OUTDATED OR MISSING CONTEXT`.
4. `different_measurement_method` — provisional/estimated/survey figures vs confirmed/audited/official figures -> routes to `OUTDATED OR MISSING CONTEXT`.
5. `minor_numerical_discrepancy` — small rounding/tally variance (`0.5%`–`5%`) -> annotated explicitly rather than forcing a false contradiction.
6. `incomplete_context_apparent_contradiction` — blanket universal headline vs qualified body summary (`headline_body_check`), universal claim vs qualified independent report, conflicting attributed quotations from distinct spokespeople (`MIXED DATABASE EVIDENCE`), or archival event-year lag (`publication_vs_event_date_warning`).

### 2.3 Source Independence & Reporting-Path Clustering
- Integrates Information DNA `classify_pair_dependency` across both `(target, candidate)` and `(candidate_i, candidate_j)` pairs via Union-Find (`_cluster_independent_paths`).
- Normalizes parent publishing organizations (e.g., `The Hindu`, `The Hindu Business`, and `The Hindu Technology` -> `The Hindu Group`) so multiple feeds from the same organization count as **one reporting path**.
- Repeated syndicated wire copies (`PTI`, `ANI`, `Reuters`, `IANS`, or `shingle Jaccard >= 0.35`) result in `independent_reporting_paths_count = 0` and strict abstention (`INSUFFICIENT DATABASE EVIDENCE`).

### 2.4 Real-World Bug Discovered & Fixed During Live Browser UAT
During live browser UAT on real ingested RSS data (`208` articles), a genuine real-world failure mode surfaced:
- **Observed Case:** The Hindu's news explainer *"An Assembly siege: What triggered the protest by tribal groups in Chhattisgarh | Explained"* matched Alt News's fact-check *"Visuals from South African festival falsely viral as Chhattisgarh assembly disruption"* and erroneously produced `CONTRADICTED BY DATABASE REPORTS`.
- **Root Cause:** The fact-check debunked **misattributed viral visuals** circulating around the protest, NOT the real protest event itself.
- **Principled Fix Applied:** Added `VISUAL_MISATTRIBUTION_DEBUNK_CUES` detection in `db_only_verification_service.py`: when a fact-check debunks unrelated/recycled visuals and the target news article is not claiming anything about viral video/visuals, the match is classified as **contextual misinformation warning** (`context` / `incomplete_context_apparent_contradiction`) rather than falsely contradicting the underlying news report. Verified with a dedicated unit test in `test_truthlens_v26.py`.

### 2.5 Full Traceability & Save-to-History
- Every evidence item returns verbatim `relevant_excerpt` (extracted directly from the stored article, never synthesized), `matched_claim`, `article_id`, `publisher`, `source_url`, `published_at`, `retrieved_at`, `discrepancy_classification`, and `source_independence_classification`.
- Added `POST /api/v1/news/{news_id}/save-investigation` so users can save any DB-only article verification directly to Investigation History (`INV-DB-...`) and export it.

---

## 3. Remaining Verification Limitations

- Verification quality is bounded by the coverage and diversity of the local `live_news_items` corpus (currently `~200` recent RSS articles heavily skewed toward English and The Hindu Group).
- Semantic matching relies on deterministic lexical, entity, cross-lingual glossary, numerical, and Information DNA signals when PyTorch transformer NLI models are blocked on Windows Application Control (`WinError 4551`).
- Uncredited syndication that completely rewrites prose without wire attribution or shared quotes cannot always be detected automatically.
