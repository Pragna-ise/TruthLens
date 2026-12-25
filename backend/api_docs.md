# TruthLens 2.0 REST API Documentation

**Base URL (Local Dev):** `http://127.0.0.1:8000`  
**Interactive OpenAPI Docs:** `http://127.0.0.1:8000/docs`

---

## 1. Health & System Status

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/health`, `/api/v1/health` | Real-time status of database, evidence corpus size, and local ML model availability. |
| `GET` | `/api/v1/system/status` | Full health breakdown: DB tables, corpus stats, ML models, multimodal capabilities, Kannada ASR status, and external provider config status. |
| `GET` | `/api/v1/system/methodology` | Transparent 9-class verdict taxonomy, source category caveats, and integrity guarantees. |
| `GET` | `/api/v1/system/corpus` | Inspect all verified local ground-truth evidence passages. |

---

## 2. Claim, URL & Cross-Lingual Verification

### `POST /api/v1/verify/claim`
Verifies plain text, headlines, or social-media posts in English or Kannada and persists full provenance.
- **Request Body:**
  ```json
  {
    "text": "The Central Government introduced an 18% GST on all savings account interest.",
    "language": "auto",
    "title": null,
    "save_to_history": true
  }
  ```
- **Response Fields:** `investigation_id`, `created_at`, `share_token`, `detected_language`, `overall_verdict` (one of 9 non-binary classes), `overall_verdict_kn`, `reasoning_summary`, `reasoning_summary_kn`, `uncertainty`, `limitations`, `claims[]` (with `statement_type`, `entities`, `sufficiency`, `independence_summary`), `supporting_sources[]`, `contradicting_sources[]`, `context_sources[]`, `conflict_graph`, `provenance`.

### `POST /api/v1/verify/url`
Validates a public HTTP(S) URL against SSRF rules (blocks loopback, private RFC1918, link-local, metadata `169.254.169.254`, non-HTTP schemes), extracts article text, and runs full verification.
- **Request Body:** `{"url": "https://example.com/article", "language": "auto", "save_to_history": true}`
- **Errors:** `400` on invalid/SSRF URL; `422` when target URL is unreachable or non-HTML.

### `POST /api/v1/compare`
Compares English and Kannada claims/reports for numerical, date, entity, scope, and polarity consistency.
- **Request Body:** `{"text_a": "...", "text_b": "...", "label_a": "English Report", "label_b": "Kannada Report"}`
- **Statuses:** `CONSISTENT` | `CONTEXTUAL_OR_EDITORIAL_DIFFERENCE` | `FACTUAL_DISCREPANCY_DETECTED` | `DIFFERENT_TOPICS`.

---

## 3. Multimodal Media Verification & Background Jobs

| Method | Endpoint | Content-Type | Description |
|---|---|---|---|
| `POST` | `/api/v1/media/image` | `multipart/form-data` | Validates image (extension, MIME, size, magic bytes), extracts EXIF/OpenCV sharpness, runs OCR if available, verifies OCR + optional `caption`. |
| `POST` | `/api/v1/media/audio` | `multipart/form-data` | Validates audio, measures real `librosa` acoustic prosody, runs Whisper ASR if available, verifies transcript + optional `transcript`. |
| `POST` | `/api/v1/media/video` | `multipart/form-data` | Validates video, creates a `processing_jobs` record, samples keyframes via OpenCV, runs OCR/FFmpeg audio extraction when available, compares spoken vs visible text (`?sync=true` for immediate completion). |
| `GET` | `/api/v1/jobs` | JSON | List recent background processing jobs. |
| `GET` | `/api/v1/jobs/{job_id}` | JSON | Poll job status (`queued`, `processing`, `completed`, `failed`) and output. |

---

## 4. Investigation History, Shareable Reports & Human Reviews

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/v1/history?page=1&page_size=20&search=&verdict=&language=&input_type=` | Paginated, searchable persisted investigation history. |
| `GET` | `/api/v1/investigations/{investigation_id}` | Retrieve full persisted investigation, conflict graph, and human reviews. |
| `DELETE` | `/api/v1/history/{investigation_id}` | Delete investigation (writes an `audit_logs` entry). |
| `POST` | `/api/v1/investigations/{investigation_id}/reviews` | Attach a human reviewer assessment (`reviewer_name`, `assessed_verdict`, `notes`). |
| `GET` | `/api/v1/reports/{share_token}?format=json\|markdown` | Retrieve reproducible shareable report in JSON or Markdown. |

---

## 5. Authentication & Local ML Inference

| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/api/v1/auth/register` | Register account (PBKDF2-HMAC-SHA256 hash) and receive HS256 Bearer token. |
| `POST` | `/api/v1/auth/login` | Authenticate with email/password. |
| `GET` | `/api/v1/auth/me` | Return authenticated profile (`Authorization: Bearer <token>`). |
| `GET` | `/api/v1/inference/health` | Per-model load status (`loaded` / `unavailable` / `disabled`). |
| `POST` | `/api/v1/inference/verify-claim` | Direct NLI head inference; returns HTTP `503` with `model_unavailable` if unavailable (never fabricates predictions). |
| `POST` | `/api/v1/inference/similarity` | Cross-lingual cosine similarity; returns HTTP `503` if unavailable. |
| `POST` | `/api/v1/inference/framing` | 3-head framing inference; returns HTTP `503` if unavailable. |
