# TruthLens 2.1 — Multimodal End-to-End Test Report

**Date:** 2026-12-23  
**Test Scripts:** `experiments/validate_real_models_and_multimodal.py`, `experiments/verify_whisper_and_relevance.py`, `backend/tests/test_truthlens_v21.py`  
**Artifacts:** `outputs/v21_real_validation.json`, `outputs/v21_whisper_and_relevance_check.json`

---

## 1. End-to-End 6-Case Bilingual Multimodal Matrix

Every required modality was tested across both **English** and **Kannada** using real repository media assets and controlled speech/FFmpeg fixtures (clearly labeled below).

| # | Modality & Lang | Input Asset | Engines Executed | Real Observed Output | Status |
|---|---|---|---|---|---|
| 1 | **English Image** | `ndtv_broadcast.jpg` (`640×360` JPEG) | PIL + EXIF + **EasyOCR (`en+kn`)** + **YuNet ONNX** + **ELA Heatmap** + Evidence Engine | Extracted 9 OCR blocks (`"SIDDARAMAIAH PRESENTS ... FIVE WELFARE SCHEMES ... 52,000 CRORE"`), YuNet detected **1 face** (`conf=0.9199`, 5 landmarks), ELA `p95=3.333`, verdict `NO_MANIPULATION_DETECTED_BY_SIGNALS`, PNG heatmap generated | **PASS (`Implemented and tested`)** |
| 2 | **Kannada Image** | `tv9_kannada_broadcast.jpg` (`640×360` JPEG) | PIL + EXIF + **EasyOCR (`en+kn`)** + **YuNet ONNX** + **ELA Heatmap** + Evidence Engine | Extracted 6 OCR blocks (`"BIGBREAKNG ಪ್ರತಿತಿಂಗಳು ಅಂದಾಜು 266 ... ಪಚಲತ ಸಂಕ್ಷಿಪ್ತ..."`), language detected `kn` (`82.1%`), abstained honestly (`INSUFFICIENT_EVIDENCE`), ELA `p95=4.667`, 0 faces | **PASS (`Implemented and tested`)** |
| 3 | **English Audio** | `en_claim_speech.wav` (controlled Windows SAPI speech fixture of 18% GST claim) | **librosa** prosody + **OpenAI Whisper `base`** + **Emotion Service** + Evidence Engine | Whisper transcribed verbatim (`0.0s–6.0s`, `lang="en"`): `"The central government introduced an 18% GST on savings account interest in the Union budget."` → Evidence Engine verified **`CONTRADICTED`**; librosa produced 67-point waveform & 2 prosodic timeline segments | **PASS (`Implemented and tested`)** |
| 4 | **Kannada Audio** | `kn_speech_fixture.wav` + Kannada transcript (`ಕೇಂದ್ರ ಬಜೆಟ್ 2024...`) | **librosa** prosody + **OpenAI Whisper `base`** (`lang="kn"`) + **Emotion Service** + Evidence Engine | Whisper executed cleanly (`status="ok"`, `0.0s–4.0s`), vocal emotion waveform generated, Kannada textual emotion detected `"Fear"` on flood/curfew text, claim verified **`SUPPORTED`** | **PASS (`Implemented and tested`; note IndicWhisper not installed)** |
| 5 | **English Video** | `ndtv_live.mp4` (`640×360`, 25 fps, 7.0 s, 175 frames) + muxed audio roundtrip | **OpenCV** keyframe stride + **EasyOCR** + **YuNet ONNX temporal scan** + **imageio-ffmpeg** audio extract | Sampled 4 OCR keyframes (`0.0s, 2.32s, 4.64s, 6.96s`), extracted full ticker text; YuNet tracked **1 face across 5/6 frames** (`00:01.4`–`00:07.0`) with ELA & luma deltas (`0` suspicious spikes); raw repo MP4 is video-only (honestly returns `no_audio_track`), while muxing `en_claim_speech.wav` + `ndtv_live.mp4` via `imageio-ffmpeg` extracted **`215,862 bytes`** of 16 kHz WAV (`status="ok"`) | **PASS (`Implemented and tested`)** |
| 6 | **Kannada Video** | `tv9_kannada_live.mp4` (`640×360`, 25 fps, 7.0 s, 175 frames) | **OpenCV** keyframe stride + **EasyOCR (`en+kn`)** + **YuNet ONNX temporal scan** + **imageio-ffmpeg** | Sampled 4 OCR keyframes extracting Kannada ticker (`"ಫ್ರೀ ಪ್ರಯಾಣಕ್ಕೆ ವರ್ಷಕ್ಕೆ ಅಂದಾಜು 3,200 ಕೋಟಿ ಖರ್ಚು"`, `"ಪ್ರತಿತಿಂಗಳು ಅಂದಾಜು 266 ಕೋಟಿ ರೂ."`), language detected `mixed` (code-switched Kannada-English), 6-frame temporal ELA scan (`p95: 7.33–8.67`) | **PASS (`Implemented and tested`)** |

---

## 2. Deepfake Detection Separation & Honest Limitations

TruthLens 2.1 restores visual forensics in `backend/app/services/deepfake_service.py` while strictly separating 4 distinct tasks:
1. **Face Detection:** Real `models/face_detection_yunet_2023mar.onnx` (OpenCV `FaceDetectorYN`, thread-safe cached instance) with Haar fallback.
2. **General Image Manipulation Signals:** Real JPEG Q=90 Error Level Analysis (ELA) residual PNG heatmap, spatial high-frequency Laplacian noise CV, face-boundary sharpness disparity, and EXIF/generative-tool software tag audit.
3. **Video Temporal Consistency:** Timestamped keyframe sampling, per-frame ELA spikes, inter-frame face center jitter and luma flicker timeline.
4. **Neural Deepfake Classifier:** Explicitly reports `pending_trained_checkpoint` (`models/deepfake_detector/model.onnx` not installed). Verdicts strictly use uncertainty language (`POTENTIAL_MANIPULATION_DETECTED`, `NO_MANIPULATION_DETECTED_BY_SIGNALS`, `INCONCLUSIVE`) and NEVER assert that a file is authentic.

---

## 3. Emotion Intelligence Verification

Tested across text (EN + KN), audio (`librosa` prosody + waveform), and video (OpenCV + YuNet landmarks):
- Supports all 7 emotion categories (`Anger`, `Fear`, `Sadness`, `Happiness`, `Surprise`, `Neutral`, `Disgust`).
- Clearly separates **Textual Emotion** (highlighted cue phrases), **Vocal Prosody** (timestamped acoustic arousal timeline + waveform envelope), and **Facial Expression Estimates** (geometric landmarks only, with mandatory disclaimer that facial appearance NEVER proves internal feelings).
- Explicitly decoupled from factual verification: emotionally charged text is NEVER labeled misinformation on emotional tone alone.

---

## 4. Known Multimodal Limitations

- **IndicWhisper (`kn`) Not Installed:** OpenAI Whisper `base` runs cleanly for English and code-switched Indian audio, but dedicated high-accuracy Kannada ASR requires installing an IndicWhisper/AI4Bharat model checkpoint (no synthetic transcripts are substituted).
- **Repository Demo MP4s Are Silent:** The original `frontend/src/assets/broadcast_videos/*.mp4` clips contain no audio track; `VideoAnalysisService` now reports `status: "no_audio_track"` instead of a generic error. Full FFmpeg extraction was verified via a muxed MP4 roundtrip (`215,862` bytes extracted).
- **Neural FER & Deepfake CNN Checkpoints Pending:** Dedicated facial expression recognition (FER) and FaceForensics++/DFDC deepfake CNN weights are not bundled; signal-level forensics and landmark telemetry are transparently distinguished from neural classification.
