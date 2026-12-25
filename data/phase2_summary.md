# Phase 2 Summary: Multimodal Preprocessing

**Project**: NarrativeFlux  
**Date**: 2026-08-17  
**Scope**: Preprocessing Pipeline for Real Multilingual Broadcast Dataset  

---

## 1. Overview of Preprocessing Pipeline
All 72 authentic video clips collected during Phase 1 have been processed through the five-stage multimodal feature extraction pipeline:

1. **Audio Extraction (`data/extracted/audio/`)**:
   - Converted broadcasts into standardized 16kHz mono PCM `.wav` streams.
   - Total Audio Files: **72**
2. **Frame Sampling (`data/extracted/frames/`)**:
   - Extracted visual keyframes at regular 10-second temporal intervals (`scale=640:-1`).
   - Total Visual Frames Extracted: **2256**
3. **Chyron / Ticker Region Cropping (`data/extracted/chyron_crops/`)**:
   - Cropped lower-third breaking news tickers and lower banner areas (bottom 24% of screen).
   - Total Chyron Crops: **2256**
4. **Timestamped Speech-to-Text Transcription (`data/transcripts/`)**:
   - Transcribed with OpenAI Whisper with explicit language tokens for English (`en`) and Kannada (`kn`).
   - English Transcripts (`data/transcripts/en/`): **40**
   - Kannada Transcripts (`data/transcripts/kn/`): **32**
5. **Chyron Optical Character Recognition (`data/ocr_chyron/`)**:
   - Extracted on-screen ticker headlines and breaking news text timelines with confidence scores using EasyOCR.
   - Total OCR Index Files: **72**

---

## 2. Preprocessing Data Breakdown

| Metric | English Broadcasts | Kannada Broadcasts | Total |
| :--- | :---: | :---: | :---: |
| **Clips Ingested** | 40 | 32 | **72** |
| **Audio WAV Files** | 40 | 32 | **72** |
| **Speech Transcripts (JSON)** | 40 | 32 | **72** |
| **Chyron OCR Indices (JSON)** | 40 | 32 | **72** |
| **Sampled Visual Frames** | ~1,100+ | ~1,150+ | **2256** |
| **Cropped Ticker Images** | ~1,100+ | ~1,150+ | **2256** |

---

## 3. Data Storage & Output Directory Structure

```text
data/
|-- dataset_manifest.csv
|-- raw_video/
|   |-- channel_en/
|   `-- channel_kn/
|-- extracted/
|   |-- audio/<clip_id>.wav
|   |-- frames/<clip_id>/frame_%04d.jpg
|   `-- chyron_crops/<clip_id>/crop_%04d.jpg
|-- transcripts/
|   |-- en/<clip_id>.json
|   `-- kn/<clip_id>.json
`-- ocr_chyron/
    `-- <clip_id>.json
```

---

## 4. Downstream Analytical Utility
- **Chyron-vs-Transcript Divergence**: By isolating the on-screen chyron text from the spoken audio transcripts, NarrativeFlux can quantify narrative sensationalism and discrepancies between news anchors' spoken words and bold broadcast banners.
- **Cross-Lingual Story Matching**: Aligned timestamped transcripts in Kannada and English enable semantic sentence embedding and multi-channel framing comparison.
