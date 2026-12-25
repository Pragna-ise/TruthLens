# TruthLens 2.3 — Evidence Engine & Claim Verification Validation

**Date:** 2026-12-23 · **Branch:** `feature/truthlens-2.3-reliability`  
**Core Files Audited & Upgraded:** `claim_service.py`, `evidence_retrieval_service.py`, `evidence_ranking_service.py`, `source_validation_service.py`, `verification_service.py`, `report_service.py`

---

## 1. Modular Evidence Provider Architecture & Real Status

| Provider Adapter | Category / Priority | Configuration Status | Timeout / SSRF / Retry | Live Verified? |
|---|---|---|---|---|
| Local Verified Ground Truth (`data/factcheck_ground_truth/`, 34 records) | Primary Stats, PIB, IFCN, Wire (Ranks 1–4) | Active by default | Local offline | **Yes** |
| Public RSS News & IFCN Feeds (11 feeds, `live_news_service.py`) | Wire, Journalism & IFCN (Ranks 3–4) | Active by default | `safe_http_get`, per-hop SSRF check, dedup | **Yes (`8–9/11` `200 OK`, `51` items)** |
| Wikimedia REST Reference API (`en.wikipedia.org`, `kn.wikipedia.org`) | Reference Knowledge Base (Rank 5) | Active (`ENABLE_WIKIPEDIA_EVIDENCE=true`) | `safe_http_get`, `4.5s` timeout, graceful unavailable | **Yes** |
| SSRF-Hardened Live Article Extractor (`fetch_external_article`) | User-supplied & RSS canonical URLs | Active (`ENABLE_LIVE_URL_FETCH=true`) | Per-hop redirect SSRF validation (`max_redirects=3`), `8s` timeout | **Yes (live Indian Express full article extracted)** |
| Google Fact Check Tools API | Independent Fact-Check (Rank 3) | **Unconfigured** (`GOOGLE_FACTCHECK_API_KEY` absent) | Graceful `unconfigured` state | **Blocked (Missing API Key)** |
| NewsAPI / Commercial Search API | News / Web Search (Rank 4–6) | **Unconfigured** (`NEWS_API_KEY` / `SEARCH_API_KEY` absent) | Graceful `unconfigured` state | **Blocked (Missing API Key)** |

---

## 2. TruthLens 2.3 Upgrades Implemented & Verified

1. **Claim Extraction (`claim_service.py`):**
   - Added normalized sentence deduplication (eliminating repeated OCR ticker & article lead claims).
   - Added `subject`, `predicate_action`, and `requires_current_info` flags while preserving `original_text` verbatim.
   - Cleanly separates factual claims from opinions, predictions, questions, satire, and short rhetorical stubs in English, Kannada, and code-mixed inputs.
2. **Citation Verification & Provenance (`source_validation_service.py` & `EvidenceCard.jsx`):**
   - Every retrieved passage carries `citation_verification`: `citation_status` (`verified_public_url` / `local_archive_reference` / `missing_citation`), `excerpt_provenance` (`local_verified_archive` / `rss_feed_summary` / `wikimedia_rest_api` / `external_factcheck_api`), `publication_date_display` (explicit `"unknown"` when undated), and `source_freshness`.
   - Added SSRF-safe `verify_live_excerpt(url, excerpt_snippet)` to verify excerpt presence on reachable external URLs without fabricating quotes.
3. **Polarity-vs-Evaluated-Claim Arbitration Fix (`verification_service.py`):**
   - Fixed `AUD-02` where a claim containing `"cancelled"` (`NEGATION_CUES`) flipped a fact-check `False` ruling into `supports`. Now compares user claim polarity against the fact-check's `evaluated_claim` polarity (`polarity_flipped = claim_has_neg != eval_claim_has_neg`).
4. **Evidence Sufficiency & Abstention:**
   - Tightened substantive-token gating (`evidence_ranking_service.py`) rejects generic overlaps (`"2026"`, `"crore"`, `"government"`), preserving honest `INSUFFICIENT_EVIDENCE` abstention on unseen claims (`EN-5`, `KN-3`).
5. **Report Traceability (`report_service.py`):**
   - Downloadable Markdown reports now label every statement with `[USER_INPUT]`, `[RETRIEVED_EVIDENCE]`, `[MODEL_OUTPUT]`, `[HEURISTIC_SIGNAL]`, or `[SYSTEM_INFERENCE]`.

---

## 3. Empirical Diagnostic Results & Known Failure Modes

Artifact: `outputs/v23_claim_and_bilingual_diagnostic.json` (**Controlled 15-case internal diagnostic — NOT an external 500-claim benchmark**):
- **English (`n=8`):** `6/8` exact match (`75.0%`, avg `956.1 ms`).
  - Honest analysis of the 2 mismatches:
    1. `EN-4` (2-claim article with 1 true + 1 false claim) returned `PARTIALLY_SUPPORTED` rather than `CONTRADICTED` — reflecting genuinely mixed article veracity rather than forcing a single negative verdict.
    2. `EN-3` (Karnataka drought relief) returned `PARTIALLY_SUPPORTED` because a secondary contextual passage triggered a competing support cue alongside `CR-2024-005` (`False`) — logged as a known multi-source stance calibration limitation.
- **Kannada (`n=5`):** `5/5` (`100.0%`, avg `918.3 ms`).
- **Code-Mixed EN–KN (`n=2`):** `2/2` (`100.0%`, avg `1903.6 ms`).

**Gate G2 & G3 Status:** `PARTIALLY PASSED` — Local retrieval, citation provenance, deduplication, abstention, and Wikimedia/RSS integration are verified, while paid external fact-check APIs remain unconfigured and independent 500-claim evaluation is pending human annotation.
