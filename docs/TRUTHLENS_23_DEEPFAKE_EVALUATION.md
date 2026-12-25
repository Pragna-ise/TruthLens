# TruthLens 2.3 — Deepfake & Digital Media Forensics Evaluation

**Date:** 2026-12-23 · **Branch:** `feature/truthlens-2.3-reliability`  
**Service & UI:** `backend/app/services/deepfake_service.py`, `frontend/src/pages/DeepfakePage.jsx`  
**Artifacts:** `outputs/v22_forensic_screening_eval.json`, `outputs/v23_forensic_sensitivity_eval.json`

---

## 1. Strict Separation of Signal-Level Screening vs. Neural Deepfake Detection

TruthLens 2.3 explicitly separates forensic tasks and **prohibits** marketing signal heuristics as a universal deepfake detector:

| Capability | Engine / Method | Status in TruthLens 2.3 |
|---|---|---|
| Face Detection | OpenCV `FaceDetectorYN` (`models/face_detection_yunet_2023mar.onnx`, thread-safe cached) + Haar fallback | **Operational & Tested** |
| General Image Manipulation Signals | JPEG Q=90 Error Level Analysis (ELA) residual PNG heatmap, spatial Laplacian high-frequency noise CV, face-boundary sharpness disparity, EXIF/PNG software tag audit | **Operational (Screening Only)** |
| Video Temporal Consistency | Bounded keyframe extraction, per-frame ELA spikes, inter-frame face center jitter & luma flicker timeline | **Operational (Screening Only)** |
| **Neural Face Manipulation / Deepfake Classifier** | Expects validated FaceForensics++/DFDC ONNX checkpoint at `models/deepfake_detector/model.onnx` | **BLOCKED (`pending_trained_checkpoint`)** |

---

## 2. Pretrained Neural Deepfake Model Assessment (Section 6.2)

- **Local Checkpoints Inspected:** `models/` contains `face_detection_yunet_2023mar.onnx` (face detection only, NOT manipulation classification), `sentence_embedder`, `claim_verifier`, and `framing_classifier`. No FaceForensics++, DFDC, or Celeb-DF classifier checkpoint is present locally.
- **Hardware & License Constraints:** Downloading and evaluating multi-hundred-MB neural deepfake checkpoints (e.g., XceptionNet/EfficientNet-B4 trained on FaceForensics++ or DFDC) plus gated benchmark datasets (FaceForensics++ requires formal academic access agreement; DFDC is ~470 GB) is infeasible in a local CPU-only workstation without approved dataset access.
- **Honest Product Decision:** Retained strict **"Signal-Level Forensic Screening · Neural Deepfake Classifier Pending"** framing across API capabilities, Markdown reports (`[HEURISTIC_SIGNAL]`), and UI banners, while preserving the clean ONNX integration slot (`models/deepfake_detector/model.onnx`).

---

## 3. Empirical Signal-Level Sensitivity Audit (`42` Images Across 7 Regimes)

Executed via `experiments/evaluate_truthlens_23_diagnostics.py` on 6 real repository broadcast frames (`outputs/v23_forensic_sensitivity_eval.json`):

| Test Regime | Expected Manipulation | Tested (`n`) | Flagged `POTENTIAL_MANIPULATION_DETECTED` | Flag Rate | Honest Interpretation |
|---|---|---|---|---|---|
| `unmodified_broadcast` | No (`False`) | 6 | `0` | **`0.0%` (FPR)** | Clean baseline on real TV frames |
| `benign_jpeg_q45` | No (`False`) | 6 | `0` | **`0.0%` (FPR)** | Resilient to moderate social-media JPEG recompression |
| `benign_resize_50pct` | No (`False`) | 6 | `0` | **`0.0%` (FPR)** | Resilient to 50% downscaling |
| `gaussian_blur` | No (`False`) | 6 | `0` | **`0.0%` (FPR)** | No false triggers on soft focus |
| `gaussian_noise` | No (`False`) | 6 | `0` | **`0.0%` (FPR)** | No false triggers on uniform sensor noise |
| `controlled_local_splice` | Yes (`True`) | 6 | `2` | **`33.3%` (TPR / `66.7%` FNR)** | **Critical Limitation:** Misses 2/3 of local splices! |
| `photoshop_exif_marker` | Yes (`True`) | 6 | `6` | **`100.0%` (TPR)** | Deterministic metadata detection when tags are not stripped |

> **Warning:** These controlled perturbation results MUST NEVER be equated with real-world FaceForensics++, DFDC, or Celeb-DF deepfake detection accuracy.

---

## 4. Gate G5 Verdict

- **Gate G5 (Deepfake Evaluation):** **`BLOCKED`** for neural deepfake detection (pending licensed FaceForensics++/DFDC dataset access and validated ONNX model weights); signal-level forensic screening is honestly labeled and empirically characterized with its `66.7%` splice false-negative rate disclosed.
