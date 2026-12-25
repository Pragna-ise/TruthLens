# TruthLens 2.2 — Authorised Live Broadcast Monitoring Architecture (Part F)

**Status:** Architectural Specification (`NOT_IMPLEMENTED` — requires licensed broadcast stream feeds & dedicated media worker cluster)  
**Critical Distinction:** TruthLens 2.2 **Live News Intelligence** ingests **public publisher RSS/Atom article feeds** (`live_news_service.py`). It does **NOT** scrape paywalled portals, bypass DRM, or monitor live television broadcasts.

---

## 1. Strict Separation: RSS Article Ingestion vs. Authorised Live Broadcast Monitoring

| Dimension | Implemented: RSS Article Feed (`live_news_service.py`) | Separate Target System: Authorised Broadcast Monitoring |
|---|---|---|
| **Input Source** | Public HTTP(S) RSS/Atom XML feeds | Licensed/authorised HLS, SRT, RTMP, or SDI partner broadcast feeds |
| **Freshness** | Polling interval (`recent_retrieved` vs `cached_historical`) | Sub-15 second rolling stream windows |
| **Media Decoding** | Static HTML/RSS text + RSS image URLs | Continuous FFmpeg demuxer (video keyframes + 16 kHz PCM audio ring buffer) |
| **Speech Recognition** | On-demand file upload (`openai-whisper-base`) | Streaming VAD + Whisper / IndicWhisper (`kn`, `en`, `hi`) worker pool |
| **Legal / Licensing** | Public RSS attribution + canonical URL links | Explicit broadcaster feed authorization, retention limits, zero DRM bypass |

---

## 2. Target Pipeline for Authorised Broadcast Streams

```
[Authorised HLS / SRT Partner Stream]
        │
        ▼ (FFmpeg Demuxer — Zero DRM Bypass)
   ┌────┴───────────────────────────────────────────┐
   ▼                                                ▼
[16 kHz PCM Ring Buffer (15–30s chunks)]   [Keyframe Extractor (1 fps)]
   │                                                │
   ├─► WebRTC-VAD / Silero Speech Segmentation      ├─► EasyOCR Lower-Third Ticker Extraction
   ├─► Whisper / IndicWhisper Streaming ASR         └─► YuNet Face & Temporal Signal Screening
   ├─► Librosa Prosody Windowing (Vocal Emotion)
   │
   ▼
[Synchronized Transcript + Ticker Alignment (EN / KN)]
   │
   ▼
[Rolling Claim Extraction & Deduplication]
   │
   ▼
[Evidence Retrieval (Primary Docs + Fact-Check APIs + Verified Index)]
   │
   ▼
[Evidence Sufficiency & Abstention Engine] ──► [PostgreSQL + WebSocket Newsroom Alert Queue]
```

---

## 3. Compliance, Licensing & Governance Guardrails

1. **No Unauthorized Scraping or DRM Circumvention:** Only ingest streams where the broadcaster or rights holder grants explicit technical access (authorized SRT/HLS token or local studio SDI capture).
2. **Honest Latency & Abstention:** Breaking broadcast claims frequently lack primary corroboration in real time; the Sufficiency Engine MUST default to `INSUFFICIENT_EVIDENCE` / `AWAITING_PRIMARY_VERIFICATION` rather than forcing live binary verdicts.
3. **Emotion vs. Verification Decoupling:** Studio vocal arousal (high dB/pitch in panel debates) must NEVER trigger a misinformation alert automatically.
4. **Retention Compliance:** Ephemeral stream buffers should auto-expire within configurable retention windows (e.g., 24 hours raw media, 30 days structured claim/citation logs).
