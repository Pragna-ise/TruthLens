# TruthLens — ClamAV, IndicWhisper Kannada ASR & Deepfake ONNX Setup Guide

This guide provides reproducible installation and verification steps for TruthLens's optional external security and AI components. TruthLens runs locally without Docker and degrades honestly whenever any optional component is absent.

---

## 1. ClamAV Malware Scanning (Community Signal Quarantine)

### Windows Installation
1. Download the official ClamAV Windows installer from `https://www.clamav.net/downloads`.
2. Copy `freshclam.conf.sample` -> `freshclam.conf` and `clamd.conf.sample` -> `clamd.conf` (comment out `Example`, set `TCPSocket 3310`, `TCPAddr 127.0.0.1`).
3. Update virus definitions and start daemon:
   ```powershell
   freshclam
   clamd
   ```
4. Verify TruthLens detects ClamAV:
   ```powershell
   python scripts/verify_optional_models.py
   ```

### Linux (Ubuntu / Debian)
```bash
sudo apt-get update && sudo apt-get install -y clamav clamav-daemon
sudo systemctl enable --now clamav-freshclam clamav-daemon
```

### Quarantine Guarantee
When ClamAV is **not** running, TruthLens **never** marks community attachments as clean. Uploads remain inside `backend/uploads/community/quarantine/` with `scan_status = quarantined_scanner_unavailable` and public previews blocked.

---

## 2. Kannada Speech Recognition (IndicWhisper)

1. Local TruthLens currently runs `openai-whisper-base` (general multilingual) with a strict anti-English-substitution guard when `language_hint="kn"`.
2. For production-grade Kannada ASR, download the open-source AI4Bharat IndicWhisper Kannada checkpoint (verify license & provenance) into:
   ```text
   models/indicwhisper_kn/
   ```
3. Run `python scripts/verify_optional_models.py` to confirm weight detection.

---

## 3. Neural Deepfake Classifier (ONNX)

1. TruthLens currently operates in **Signal-Level Forensic Screening** mode (OpenCV YuNet face detection, JPEG ELA heatmap, spatial Laplacian noise consistency, EXIF audit, video temporal jitter).
2. To enable neural face-manipulation classification, place a separately validated FaceForensics++/DFDC ONNX checkpoint at:
   ```text
   models/deepfake_detector/model.onnx
   ```
3. Verify loading with `python scripts/verify_optional_models.py`. Never claim universal deepfake detection or "authentic" solely from the absence of ELA/EXIF anomalies.
