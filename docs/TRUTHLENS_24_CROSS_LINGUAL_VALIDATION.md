# TruthLens 2.4 — Cross-Lingual English & Kannada Validation Report

**Date:** 2026-12-25  
**Scope:** Separately reports English and Kannada verification, Narrative Evolution comparison, and Information DNA propagation capabilities without falsely claiming language parity.

---

## 1. Architectural Guarantees Implemented for Kannada & English

1. **Verbatim Preservation:** Original Kannada Unicode text (`U+0C80–U+0CFF`) is stored unmodified in `narrative_articles.raw_text`, `narrative_claims.original_sentence`, and `cross_lingual_comparisons.original_text_a/b`. Kannada inputs are never silently replaced with machine-guessed English translations.
2. **Unit-Aware Cross-Lingual Numerals:** `narrative_intelligence_service._parse_quantity()` normalizes both English (`lakh crore`, `crore`, `lakh`, `%`, `km`) and Kannada (`ಲಕ್ಷ ಕೋಟಿ`, `ಕೋಟಿ`, `ಲಕ್ಷ`, `ಶೇಕಡಾ`, `ಕಿಮೀ`, `ಜನರು`, `ತಾಲೂಕು`) into compatible scalar dimensions so equivalent EN/KN claims (`Rs 11.11 lakh crore` vs `ರೂ 11.11 ಲಕ್ಷ ಕೋಟಿ`) align cleanly without false contradictions.
3. **Translation Ambiguity Abstention:** When an English and Kannada claim pair shares only a single broad entity with low lexical bridge overlap (`< 0.16`) and no matching numbers, Narrative Evolution Intelligence assigns `translation_ambiguity_abstained` / `incomparable` instead of declaring a false contradiction.
4. **Non-Assumption of Translation Direction (Information DNA):** When English and Kannada articles report the same event without an explicit URL or publisher citation, Information DNA classifies the pair as **`possible_cross_lingual_similarity`**, NEVER assuming Kannada was translated from English (or vice versa). Only explicit citation/linking produces `confirmed_cross_lingual_citation`.

---

## 2. Language-Specific Results (Reported Separately)

| Pipeline / Test Suite | English (EN) | Kannada (KN) | Code-Mixed (EN+KN) | Honesty / Blocker Status |
|---|---|---|---|---|
| **Core Claim Verification (Controlled Diagnostic)** | 8 / 8 (`v23_claim_and_bilingual_diagnostic.json` + v2.4 B1 actor-swap guard verified) | 5 / 5 controlled cases verified | 2 / 2 controlled cases verified | Internal diagnostic only; 500-claim external human benchmark is **`PENDING EXTERNAL VALIDATION`**. |
| **Narrative Evolution EN–KN Alignment** (`test_narrative_f03_f11`) | Verified | Verified (verbatim Kannada + `ಲಕ್ಷ ಕೋಟಿ` scaling + ambiguity abstention) | Supported via `multilingual_service` | Software verified; real-world Kannada newsroom benchmark **`PENDING EXTERNAL VALIDATION`**. |
| **Information DNA Cross-Lingual Propagation** (`test_dna_s10_s11`) | Verified | Verified (`possible_cross_lingual_similarity` without citation; `confirmed_cross_lingual_citation` with URL) | Supported | Controlled fixture verified (`cross_lingual_propagation_honesty_passed: true`). |
| **Speech Recognition (Audio/Video)** | Faster-Whisper `base` operational | General Whisper multilingual fallback only (**IndicWhisper Kannada weights not installed locally**) | Degraded on heavy code-switching | **Kannada ASR parity NOT achieved** — documented honestly. |
| **Neural Framing Model (`FramingAdapterHead`)** | Trained primarily on EN data | Lower confidence / EN-biased | EN-biased | **Language parity NOT claimed.** |
