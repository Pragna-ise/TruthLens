# TruthLens 2.6 — Bilingual AI Validation & 500-Claim Benchmark Report

**Mandatory Requirement A Status:** **WORKFLOW COMPLETE · REAL-WORLD EVALUATION PENDING EXTERNAL HUMAN VALIDATION (`0 / 500` HUMAN-ANNOTATED CLAIMS)**  
**Harness:** `experiments/evaluate_truthlens_26_bilingual_benchmark.py` -> `outputs/v26_bilingual_benchmark_eval.json`  
**Schema & Template:** `data/benchmarks/bilingual_500_schema.json`, `data/benchmarks/bilingual_500_annotation_template.csv`

---

## 1. Mandatory Requirement A — Exact Honest Status of the 500-Example Human Benchmark

| Benchmark Metric | Actual Verified Value |
|---|---|
| Target Distinct Bilingual Claims | **500** (`250` EN + `250` KN/Code-Mixed) |
| Current Genuinely Human Dual-Annotated Claims | **0** |
| Remaining Human Annotation Gap | **500** |
| Template Placeholder Rows Present | `2` (`TL500-EN-0001`, `TL500-KN-0001` — explicitly excluded from counts) |
| Schema Validated | **Yes** (`19` required dual-annotator, adjudication, split & publisher columns) |
| Cohen's Kappa Inter-Annotator Agreement Formula | **Implemented & unit-verified** (`kappa = 1.0`, `0.5`, `0.6875` self-checks) |
| Event-Disjoint & Publisher-Aware Leakage Validator | **Implemented & verified** |
| Overall Benchmark Status | **`PENDING_EXTERNAL_VALIDATION`** |

**Scientific Integrity Guarantee:** Zero synthetic examples, zero LLM-generated annotators, and zero duplicated claims were fabricated to inflate progress. TruthLens cannot claim externally validated real-world EN or KN accuracy until independent bilingual human annotators populate and adjudicate the 500 event-disjoint claims.

---

## 2. Separate Internal Software Diagnostics (EN vs KN vs Code-Mixed)

> Clearly labeled `INTERNAL_SOFTWARE_DIAGNOSTIC_ONLY` (`11` deterministic software checks across claim extraction, NER, numerical parsing, language detection, and local corpus verification — NOT external generalization metrics).

| Language Slice | Diagnostic Cases | Language Detection | Claim Check-Worthiness | NER / Entity Hit | Numerical Extraction | Local Corpus Verdict Match |
|---|---:|---:|---:|---:|---:|---:|
| **English (`en`)** | 4 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 |
| **Kannada (`kn`)** | 4 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 |
| **Code-Mixed (`mixed`)** | 3 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | **0.6667** |

**Honest Code-Mixed Finding:** On `"ISRO Chandrayaan-3 mission budget Rs 615 crore ಎಂದು ಬೆಂಗಳೂರು ಅಧಿಕಾರಿಗಳು ತಿಳಿಸಿದ್ದಾರೆ"`, the local 34-record static corpus did not contain the exact `Rs 615 crore` figure, causing the verifier to abstain (`INSUFFICIENT_EVIDENCE`) rather than guessing `SUPPORTED`. Meanwhile, in the DB-only adversarial evaluation (`ADV-13` Kannada & `ADV-14` Code-Mixed) where matching DB articles exist, both `ADV-13` and `ADV-14` succeeded (`1.0000`).

---

## 3. Speech Recognition (Whisper vs Missing IndicWhisper) Honesty Audit

- **English ASR:** Local `openai-whisper-base` runs on CPU via `librosa` PCM loading when `ENABLE_ML_MODELS=true` (subject to Windows Application Control PyTorch DLL policy).
- **Kannada ASR (`IndicWhisper`):** Dedicated `IndicWhisper` Kannada model weights are **NOT installed locally** (`indic_whisper_configured: False`, `indic_whisper_available: False`).
- **TruthLens 2.6 Anti-Substitution Guard (`audio_analysis_service.py`):** When `language_hint == "kn"`, if general `openai-whisper-base` returns empty text or English-only script instead of Kannada script, TruthLens explicitly sets `status = "kannada_asr_degraded"` with a clear `language_warning` and **NEVER silently substitutes an English transcript as verified Kannada output**.

---

## 4. Known Bilingual Limitations & Imbalance

- **Live News Corpus Imbalance:** Live database inspection (`208` articles during browser UAT) shows **88.46% English**, **8.65% Kannada**, and **2.88% Code-Mixed** — driven in part by `Vijaya Karnataka` RSS returning `HTTP 404 NOT_FOUND` and `Google News Kannada` including English metadata/aggregator links.
- **Kannada NER & Glossary Reliance:** Cross-lingual alignment relies heavily on curated civic/domain glossaries (`KN_TO_EN_GLOSSARY`) when PyTorch multilingual embeddings cannot execute locally.
- **No Language Parity Claim:** English and Kannada do NOT yet have externally verified parity.
