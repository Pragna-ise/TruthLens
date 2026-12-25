# TruthLens 2.3 — English & Kannada Bilingual Validation Report

**Date:** 2026-12-23 · **Branch:** `feature/truthlens-2.3-reliability`  
**Core Files:** `multilingual_service.py`, `cross_lingual_service.py`, `claim_service.py`, `verification_service.py`, `image_analysis_service.py`, `audio_analysis_service.py`  
**Artifacts:** `outputs/v21_real_validation.json`, `outputs/v21_whisper_and_relevance_check.json`, `outputs/v23_claim_and_bilingual_diagnostic.json`, `outputs/v22_bilingual_benchmark_report.json`

---

## 1. Stage-by-Stage Language Provenance & Preservation Guarantees

TruthLens 2.3 enforces strict multilingual provenance via `multilingual_service.build_language_stage_trace(...)` embedded in every investigation's `provenance.language_stage_trace`:
- **Original Kannada Text Preserved Verbatim:** `original_input_preserved: true`; Kannada text is NEVER silently overwritten with a guessed English translation.
- **Separate Cross-Lingual Alignment:** Glossary expansion (`KN_TO_EN_GLOSSARY`, expanded in v2.3 with drought/NDRF, RBI/inflation, health, transport, and civic terms) and phonetic transliteration run strictly in the retrieval bridge while storing exact `cross_lingual_mappings` and `translation_uncertainty_note`.
- **Dual-Language Explanations:** Both `reasoning_summary` (EN) and `reasoning_summary_kn` (KN) + `overall_verdict_kn` are generated and verified in Vitest frontend tests (`TruthLensApp.test.jsx`) and live browser UAT.

---

## 2. Separate Performance Breakdown: English vs. Kannada vs. Code-Mixed

| Pipeline Component | English (`en`) Verified Performance | Kannada (`kn`) Verified Performance | Code-Mixed (`mixed`) Verified Performance | Honest Limitations |
|---|---|---|---|---|
| **Language Detection** | `8/8` (`100%`) | `5/5` (`100%`) | `2/2` (`100%`) | Deterministic Unicode ratio; Romanized Kannada ("Kanglish") detects as `en` |
| **Controlled Claim Verification Diagnostic** (`outputs/v23_claim_and_bilingual_diagnostic.json`, internal only) | `6/8` (`75.0%`, avg `956 ms`) | `5/5` (`100.0%`, avg `918 ms`) | `2/2` (`100.0%`, avg `1904 ms`) | Small internal dev diagnostic (`n=15`); NOT an external benchmark |
| **PyTorch MiniLM Embedder** (`outputs/v21_real_validation.json`) | Shape `[1, 256]`, `226.7 ms` | Shape `[1, 256]`, `61.0 ms` | Supported via multilingual tokenizer | Cross-lingual cosine on same story `0.24` vs unrelated `0.07` |
| **PyTorch `ClaimInteractionHead` (NLI)** | `p(contradicted)=0.9989` on 18% GST debunk | `p(contradicted)=0.9943` on KN 18% GST debunk | Advisory signal only | Trained on 22 unique English claims; overconfident on OOD pairs |
| **PyTorch `FramingAdapterHead`** | Correct (`Bengaluru Water Crisis`, `conf=0.546`) | **Degraded** (misclassified event, `conf=0.230`) | Degraded on heavy Kannada | Trained primarily on English; explicitly flagged in reports |
| **EasyOCR** | `ok` (`9` blocks on `ndtv_broadcast.jpg`) | `ok` (`6` blocks on `tv9_kannada_broadcast.jpg`) | `ok` on `tv9_kannada_live.mp4` | Noisy ticker fonts introduce character errors |
| **Speech Recognition (ASR)** | `openai-whisper-base` verbatim transcription (`0.0s–6.0s`) | `openai-whisper-base` (`lang="kn"`, basic) | Basic | **AI4Bharat IndicWhisper (`kn`) NOT installed** |
| **RSS News Filtering** (`/live-news`) | `45` EN items across 7 feeds | `6` Kannada/mixed items (`OneIndia Kannada`) | Included in `kn` filter | `vijayakarnataka_kn` RSS returns `404`; Google News `kn` intermittently `429` |
| **Cross-Lingual Consistency** (`cross_lingual_service.py`) | Verified EN ↔ KN numeric conflict, scope asymmetry (`ಎಲ್ಲಾ`), different topics | Verified without flagging editorial phrasing as misinformation | Verified | Requires parallel human evaluation on real bilingual news pairs |

---

## 3. Independent 500-Claim Bilingual Benchmark Status

- **Status:** `PENDING_HUMAN_DATA_COLLECTION` (`0 / 500` dual-human-annotated rows; `0` fabricated annotations; event-disjoint leakage detector verified in `experiments/evaluate_bilingual_benchmark.py`).
- **Gate G4 Status:** `PENDING EXTERNAL VALIDATION` (functional EN, KN, and code-mixed execution verified end-to-end, but independent human-annotated generalization metrics remain outstanding).
