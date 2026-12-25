# TruthLens 2.1 — Real AI Model Execution & Validation Report

**Date:** 2026-12-23  
**Validation Scripts:** `experiments/validate_real_models_and_multimodal.py`, `experiments/verify_whisper_and_relevance.py`  
**Output Artifacts:** `outputs/v21_real_validation.json`, `outputs/v21_whisper_and_relevance_check.json`

---

## 1. Root-Cause Diagnosis & Repair of `WinError 4551`

During TruthLens 2.0 testing, importing `torch` failed with `OSError: [WinError 4551] An Application Control policy has blocked this file` on `torch_python.dll`. Deep environment inspection in TruthLens 2.1 isolated **two distinct root causes**:

1. **Windows AppContainer Sandbox Policy (`WinError 4551`):** Inside restricted Windows AppContainer sandboxed shells, Windows Application Control blocks loading user-site compiled DLLs under `%APPDATA%\Python\Python314\site-packages\torch\lib\torch_python.dll`. In a normal local user Python process (outside AppContainer), `torch 2.13.0+cpu` imports natively with zero errors.
2. **PyTorch / TorchVision ABI Mismatch:** Even outside the sandbox, `torchvision 0.28.0` was mismatched against `torch 2.13.0+cpu`, raising `RuntimeError: operator torchvision::nms does not exist`, which prevented both HuggingFace `transformers` (`BertModel`) and `easyocr` from loading.
   - **Fix Executed:** `python -m pip install --upgrade torchvision --no-deps` → upgraded cleanly to **`torchvision 0.29.2+cpu`**, restoring full native CPU inference for `transformers`, `sentence_embedder`, `claim_verifier`, `framing_classifier`, `easyocr`, and `openai-whisper`.

---

## 2. Reproducible Local Runtime Environment

| Component | Verified Version / Binary | Execution Mode |
|---|---|---|
| Python | `3.14.6` (`C:\Python314\python.exe`) | Native Windows x86_64 |
| PyTorch | `2.13.0+cpu` | CPU (native) |
| TorchVision | `0.29.2+cpu` | CPU (native) |
| Transformers | Loaded local `paraphrase-multilingual-MiniLM-L12-v2` (199/199 weights) | Offline local checkpoint (`ALLOW_REMOTE_MODEL_DOWNLOAD=false`) |
| EasyOCR | `en` + `kn` CRAFT + CRNN | CPU (native) |
| OpenAI Whisper | `openai-whisper` (`base` checkpoint) | CPU via `librosa` 16 kHz float32 input |
| OpenCV DNN (YuNet) | `models/face_detection_yunet_2023mar.onnx` (`cv2.FaceDetectorYN`) | Native C++ ONNX (no PyTorch required) |
| FFmpeg | `imageio-ffmpeg` (`ffmpeg-win-x86_64-v9.0.2.exe`) | Auto-discovered by `VideoAnalysisService._resolve_ffmpeg_binary()` |

---

## 3. Genuine PyTorch Inference Benchmarks (Actual Measured Values)

Measured via `experiments/validate_real_models_and_multimodal.py` (`tracemalloc` + `time.perf_counter()`):

- **Cold Load Time (all 4 models — Backbone + Sentence Embedder + Claim Verifier + Framing Classifier):** **`65.77 s`**
- **Python Traced Memory:** Current **`175.19 MB`**, Peak **`294.69 MB`**
- **Device:** `cpu` (automatic CPU fallback verified; no CUDA required)

| Model / Task | Input Language | Output Tensor / Result | Measured Latency / Score |
|---|---|---|---|
| `CrossLingualSentenceEmbedder` | English | Shape `[1, 256]` | **`226.65 ms`** (first warm call) |
| `CrossLingualSentenceEmbedder` | Kannada (`ಕನ್ನಡ`) | Shape `[1, 256]` | **`60.96 ms`** |
| Cross-Lingual Cosine Similarity (Same Story EN–KN) | EN ↔ KN | `cosine_similarity = 0.2418` (`projected = 0.2803`) | Higher than unrelated (`0.0672`), confirming real non-constant embeddings |
| Cross-Lingual Cosine Similarity (Unrelated EN–EN) | EN ↔ EN | `cosine_similarity = 0.0672` (`projected = 0.1069`) | Clean separation vs same-story pair |
| `ClaimInteractionHead` (NLI) | English (18% GST claim vs PIB debunk) | `verdict = "contradicted"`, `p(contradicted) = 0.9989` | Real forward pass |
| `ClaimInteractionHead` (NLI) | Kannada (18% GST claim vs EN PIB debunk) | `verdict = "contradicted"`, `p(contradicted) = 0.9943` | Real cross-lingual forward pass |
| `FramingAdapterHead` | English (Bengaluru water crisis) | `Bengaluru Water Crisis` (`conf = 0.5462`), blame: `CWMA Directives & Tamil Nadu Demands` | Real forward pass |
| `FramingAdapterHead` | Kannada (Bengaluru water crisis) | `Chandrayaan-3 Lunar Mission` (`conf = 0.2297`) | **Honest Limitation:** Framing head was trained primarily on English text and degrades on pure Kannada script; low confidence (`0.2297`) reflects genuine uncertainty. |

---

## 4. Critical Model Calibration Finding & Engineering Safeguard

Executing live PyTorch inference revealed an important real-world calibration property:
- The bundled local `ClaimInteractionHead` was trained on a small 22-unique-claim English broadcast corpus and produces overconfident softmax scores (`0.99+`) on out-of-distribution OCR text pairs (e.g., returning `supported: 0.997` when comparing a Karnataka Budget OCR string to a Union Budget PTI wire report).
- **Mitigation Verified:** TruthLens 2.1 treats the NLI model strictly as **one advisory signal** (`nli_signal`) alongside BM25/TF-IDF lexical matching, tightened substantive-token/entity relevance gating (`evidence_ranking_service.py`), numerical consistency checks, and the 7-dimension Evidence Sufficiency Engine. It NEVER surfaces raw uncalibrated NLI softmax scores as a "probability of truth."

---

## 5. Model-Unavailable Behavior Verified

- Tested in `backend/tests/test_truthlens_v2.py::test_model_unavailable_returns_structured_503_not_fabricated_verdict` (`ENABLE_ML_MODELS=false`):
  - `/api/v1/system/models` reports explicit `available: false` and error reason.
  - Dedicated ML endpoints return structured **HTTP `503`** (`status: "model_unavailable"`) — zero static `0.92` or `"SUPPORTED"` fallbacks remain anywhere in the codebase.

---

## 6. Feature Status Summary

- **PyTorch MiniLM Backbone + Sentence Embedder + Claim Verifier + Framing Head:** `Implemented and tested` (with documented Kannada framing-head limitation)
- **OpenAI Whisper (`base`) ASR:** `Implemented and tested`
- **EasyOCR (`en` + `kn`):** `Implemented and tested`
- **OpenCV YuNet ONNX Face Detector:** `Implemented and tested`
- **Dedicated Neural Deepfake CNN (FaceForensics++/DFDC):** `Pending model or dataset` (clean integration interface at `models/deepfake_detector/model.onnx`)
