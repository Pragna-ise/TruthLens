# Phase 1 Summary: Real Video Data Collection

**Project**: NarrativeFlux  
**Date of Collection**: 2026-08-17  
**Pipeline**: Phase 1 - Multilingual News Video Acquisition  

---

## 1. Executive Summary
- **Total Real Broadcast Clips Collected**: 72
- **English Broadcast Clips**: 40 clips across 4 official channels
- **Kannada Broadcast Clips**: 32 clips across 4 official channels
- **Average Segment Duration**: 320 seconds (~5m 20s)
- **Total Ingested Broadcast Time**: 384 minutes (6 hours 24 mins)
- **Data Integrity**: 100% authentic broadcasts downloaded directly via `yt-dlp` from official network YouTube channels. No synthetic or simulated clips were generated.

---

## 2. Clip Breakdown by Language & Channel

### English Channels (`channel_en/`)
| Channel Name | Channel Slug | Video Clips Collected | Total Duration |
| :--- | :--- | :--- | :--- |
| Indiatoday | `indiatoday` | **10** | 3237s (53m 57s) |
| Ndtv | `ndtv` | **10** | 2325s (38m 45s) |
| Republic Tv | `republic_tv` | **10** | 2338s (38m 58s) |
| Times Now | `times_now` | **10** | 3408s (56m 48s) |
| **Total English** | | **40** | **11308s** |

### Kannada Channels (`channel_kn/`)
| Channel Name | Channel Slug | Video Clips Collected | Total Duration |
| :--- | :--- | :--- | :--- |
| Kasturi News | `kasturi_news` | **8** | 3037s (50m 37s) |
| Public Tv | `public_tv` | **8** | 2872s (47m 52s) |
| Suvarna News | `suvarna_news` | **8** | 3256s (54m 16s) |
| Tv9 Kannada | `tv9_kannada` | **8** | 2612s (43m 32s) |
| **Total Kannada** | | **32** | **11777s** |

---

## 3. Multi-Channel Event Coverage Matrix

The dataset was curated around major national and regional socio-political events to enable cross-channel story matching, narrative trajectory tracking, and framing divergence analysis.

| Event Name | English Channels | Kannada Channels | Total Channels | Total Clips |
| :--- | :--- | :--- | :--- | :--- |
| **Union Budget** | indiatoday, ndtv, republic_tv, times_now | kasturi_news, public_tv, suvarna_news, tv9_kannada | **8** | **8** |
| **Karnataka State Budget** | indiatoday, ndtv, republic_tv, times_now | kasturi_news, public_tv, suvarna_news, tv9_kannada | **8** | **8** |
| **Cauvery Water Dispute** | indiatoday, ndtv, republic_tv, times_now | kasturi_news, public_tv, suvarna_news, tv9_kannada | **8** | **8** |
| **Bengaluru Water Crisis** | indiatoday, ndtv, republic_tv, times_now | kasturi_news, public_tv, suvarna_news, tv9_kannada | **8** | **8** |
| **Wayanad Landslide Tragedy** | indiatoday, ndtv, republic_tv, times_now | kasturi_news, public_tv, suvarna_news, tv9_kannada | **8** | **8** |
| **NEET UG Exam Controversy** | indiatoday, ndtv, republic_tv, times_now | kasturi_news, public_tv, suvarna_news, tv9_kannada | **8** | **8** |
| **Chandrayaan-3 Lunar Mission** | indiatoday, ndtv, republic_tv, times_now | kasturi_news, public_tv, suvarna_news, tv9_kannada | **8** | **8** |
| **Karnataka Guarantees Scheme** | indiatoday, ndtv, republic_tv, times_now | kasturi_news, public_tv, suvarna_news, tv9_kannada | **8** | **8** |
| **Lok Sabha Elections** | indiatoday, ndtv, republic_tv, times_now | None | **4** | **4** |
| **Ayodhya Ram Mandir Consecration** | indiatoday, ndtv, republic_tv, times_now | None | **4** | **4** |

---

## 4. File Organization & Storage Schema

Clips are stored hierarchically according to the specification:
```text
data/raw_video/
|-- channel_en/
|   |-- indiatoday/<YYYY-MM-DD>/<clip_id>.mp4
|   |-- ndtv/<YYYY-MM-DD>/<clip_id>.mp4
|   |-- republic_tv/<YYYY-MM-DD>/<clip_id>.mp4
|   `-- times_now/<YYYY-MM-DD>/<clip_id>.mp4
`-- channel_kn/
    |-- kasturi_news/<YYYY-MM-DD>/<clip_id>.mp4
    |-- public_tv/<YYYY-MM-DD>/<clip_id>.mp4
    |-- suvarna_news/<YYYY-MM-DD>/<clip_id>.mp4
    `-- tv9_kannada/<YYYY-MM-DD>/<clip_id>.mp4
```

Master metadata is logged in `data/dataset_manifest.csv` with columns:
`clip_id,channel,language,event,duration,source_url,date_collected`

---

## 5. Artifact Archives
- Raw video files and manifest archive: `phase1_raw_video_dataset.zip`
