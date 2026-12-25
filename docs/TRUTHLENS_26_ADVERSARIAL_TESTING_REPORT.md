# TruthLens 2.6 — Adversarial Verification & Community Testing Report

**Scripts Executed:**
- `experiments/evaluate_truthlens_26_verification.py` -> `outputs/v26_adversarial_verification_eval.json`
- `experiments/evaluate_truthlens_26_community.py` -> `outputs/v26_adversarial_community_eval.json`

> **CRITICAL SCIENTIFIC HONESTY NOTICE:** Both evaluation harnesses run against **controlled, event-disjoint adversarial fixtures** designed to expose algorithmic bugs and verify abstention/security invariants. They are **NOT** a substitute for real-world human-annotated benchmark evaluation (which remains `PENDING EXTERNAL VALIDATION` at `0 / 500` items).

---

## 1. Fifteen-Scenario Adversarial Verification Evaluation

Each scenario ran in an isolated temporary SQLite database containing cross-event distractor articles drawn from other clusters, verifying zero cross-event leakage (`event_disjoint_verified: true`, `unique_target_publishers: 15`).

### Aggregate Controlled Metrics
| Metric | Result (Controlled Fixtures) |
|---|---:|
| Total Adversarial Scenarios | **15** |
| Exact Match Accuracy | **1.0000 (15 / 15)** |
| Macro Precision / Recall / F1 | **1.0000 / 1.0000 / 1.0000** |
| False Contradiction Rate | **0.0000 (0%)** |
| False Support Rate | **0.0000 (0%)** |
| Abstention Rate (`INSUFFICIENT DATABASE EVIDENCE`) | **0.2667 (4 / 15)** |
| Selective Accuracy (Non-Abstained) | **1.0000** |
| Evidence Retrieval Recall@1 / Recall@3 / Recall@5 | **1.0000 / 1.0000 / 1.0000** |
| Citation Correctness (non-self, URL, publisher, excerpt) | **1.0000** |
| Source Independence Classification Accuracy | **1.0000 (15 / 15)** |

### Scenario-by-Scenario Breakdown
| ID | Adversarial Case | Lang | Expected Verdict | Predicted Verdict | Indep. Paths | Status |
|---|---|---|---|---|---:|---|
| ADV-01 | Two articles repeating same false/syndicated claim (PTI copy) | EN | `INSUFFICIENT DATABASE EVIDENCE` | `INSUFFICIENT DATABASE EVIDENCE` | 0 / 0 | PASS |
| ADV-02 | Outdated casualty figure superseded by later revision | EN | `OUTDATED OR MISSING CONTEXT` | `OUTDATED OR MISSING CONTEXT` | 0 / 0 | PASS |
| ADV-03 | Different reporting periods (`Q1 2025` vs `Q2 2025`) | EN | `OUTDATED OR MISSING CONTEXT` | `OUTDATED OR MISSING CONTEXT` | 0 / 0 | PASS |
| ADV-04 | Similar wording, different events/dates (`Nov 4` vs `Aug 19`) | EN | `INSUFFICIENT DATABASE EVIDENCE` | `INSUFFICIENT DATABASE EVIDENCE` | 0 / 0 | PASS |
| ADV-05 | Same event reported from different datelines (`New Delhi` vs `Bengaluru`) | EN | `SUPPORTED BY DATABASE REPORTS` | `SUPPORTED BY DATABASE REPORTS` | 1 / 1 | PASS |
| ADV-06 | Incorrect entity matching (swapped `RBI` vs `NTA`) | EN | `INSUFFICIENT DATABASE EVIDENCE` | `INSUFFICIENT DATABASE EVIDENCE` | 0 / 0 | PASS |
| ADV-07 | Incorrect numerical matching (`50 km` vs `Rs 50 crore`) | EN | `INSUFFICIENT DATABASE EVIDENCE` | `INSUFFICIENT DATABASE EVIDENCE` | 0 / 0 | PASS |
| ADV-08 | Misleading blanket headline vs qualified body summary | EN | `OUTDATED OR MISSING CONTEXT` | `OUTDATED OR MISSING CONTEXT` | 0 / 0 | PASS |
| ADV-09 | Conflicting attributed quotations (Karnataka vs Tamil Nadu officials) | EN | `MIXED DATABASE EVIDENCE` | `MIXED DATABASE EVIDENCE` | 1 / 1 | PASS |
| ADV-10 | Universal claim missing scope qualifiers vs qualified report | EN | `OUTDATED OR MISSING CONTEXT` | `OUTDATED OR MISSING CONTEXT` | 0 / 0 | PASS |
| ADV-11 | Three syndicated `ANI` reports must NOT count as independent | EN | `INSUFFICIENT DATABASE EVIDENCE` | `INSUFFICIENT DATABASE EVIDENCE` | 0 / 0 | PASS |
| ADV-12 | Conflicting publication year (`2026`) vs archival event (`2021`) | EN | `OUTDATED OR MISSING CONTEXT` | `OUTDATED OR MISSING CONTEXT` | 0 / 0 | PASS |
| ADV-13 | English & Kannada articles describing same Union Budget outlay | KN | `SUPPORTED BY DATABASE REPORTS` | `SUPPORTED BY DATABASE REPORTS` | 1 / 1 | PASS |
| ADV-14 | Code-mixed EN-KN false GST claim vs Factly debunk | MIXED | `CONTRADICTED BY DATABASE REPORTS` | `CONTRADICTED BY DATABASE REPORTS` | 1 / 1 | PASS |
| ADV-15 | Non-objectively verifiable opinion statement | EN | `OPINION / NOT OBJECTIVELY VERIFIABLE` | `OPINION / NOT OBJECTIVELY VERIFIABLE` | 0 / 0 | PASS |

### Bugs Caught & Repaired by Adversarial Testing
1. **`ADV-09` Initial Failure:** First run returned `CONTRADICTED BY DATABASE REPORTS` instead of `MIXED DATABASE EVIDENCE` because `extract_citations_and_docs()` in `article_provenance_utils.py` lacked `re.IGNORECASE`, failing to capture `"According to ..."` at the start of sentences. Fixed cleanly; `ADV-09` now passes.
2. **Live RSS Visual-Debunk False Contradiction:** Live browser testing caught Alt News visual-misattribution debunks contradicting real protest news explainers; repaired with `VISUAL_MISATTRIBUTION_DEBUNK_CUES` contextual routing.

---

## 2. Eleven-Scenario Adversarial Community Signal Evaluation

| Metric | Result (Controlled Fixtures) |
|---|---:|
| Total Adversarial Cases | **11 / 11 Passed (100%)** |
| Matching Precision | **1.0000** |
| Matching Recall | **1.0000** |
| False-Match Rate | **0.0000 (0%)** |

All 11 scenarios passed cleanly (`COMM-01` through `COMM-11`), verifying fabricated-report non-corroboration, exact duplicate linking, distinct eyewitness preservation, unrelated-city rejection, wrong-date (`>30d`) rejection, conflicting-location rejection, post-news timestamp honesty (`reported_before_article_published = False`), non-auto-confirmation, EICAR & `.exe` rejection + unavailable-ClamAV quarantine + clean-ClamAV release, public receipt non-leakage, and SSE reviewer-scope isolation.
