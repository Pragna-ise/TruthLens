# Phase 6 Summary: FastAPI Backend & Machine Learning Serving API

**Project**: NarrativeFlux  
**Date**: 2026-08-17  
**Status**: Production-Ready API Implementation & Fully Tested  

---

## 1. Overview & Architecture

The **NarrativeFlux FastAPI Backend** provides high-performance asynchronous REST endpoints to serve:
1. **Knowledge Graph Queries**: Query Neo4j-structured nodes and edges by channel, event, and temporal date ranges.
2. **On-Demand Multilingual Model Inference**: Run the Phase 4 fine-tuned models (Framing & Actor Attribution Classifier, NLI Claim Verifier, and Multilingual Dense Sentence Embedder) on new or unseen broadcast transcripts.
3. **Analytics & Bias Index Scoring**: Serve precomputed empirical Bias Index rankings, Node2Vec framing clusters, and on-screen visual airtime statistics.
4. **Fact-Checking & Provenance Verification**: Serve PIB Fact Check advisories, data.gov.in official statistical datasets, and IFCN independent fact-checks.

---

## 2. API Endpoints & Specification

| Method | Endpoint | Description | Query / Body Parameters |
| :--- | :--- | :--- | :--- |
| `GET` | `/health` | API health check, indexing status, and model states | None |
| `GET` | `/events` | List of all 10 tracked news events with coverage metadata | `language` (`en` / `kn`) |
| `GET` | `/events/{event_name}` | Detailed coverage, framing breakdown, and associated fact checks for an event | `event_name` (Path) |
| `GET` | `/channels` | List of all 8 broadcast channels with airtime and Bias Index summary | `language` (`en` / `kn`) |
| `GET` | `/channels/{channel_id}` | Detailed channel profile, visual shot breakdown, and top blame/sympathy targets | `channel_id` (Path) |
| `GET` | `/bias-index` | Comprehensive Bias Index rankings, per-story scores, and rolling timelines | None |
| `GET` | `/clusters` | 3 Node2Vec channel framing clusters, similarity matrix, and baseline distances | None |
| `GET` | `/fact-checks` | List all official PIB and independent fact-check advisories | `source` (Filter) |
| `GET` | `/fact-checks/{clip_id}` | Extracted claims, ground truth pairs, and verification verdicts for a clip | `clip_id` (Path) |
| `GET` | `/timeline` | Chronological broadcast timeline grouped by date and event | `event`, `channel` |
| `GET` | `/graph` | Filterable Knowledge Graph nodes and edges | `channel`, `event`, `date_from`, `date_to` |
| `POST` | `/inference/framing` | Run multi-task framing and actor attribution classifier on text | `{"text": "..."}` |
| `POST` | `/inference/verify-claim` | Verify factual claim against ground truth evidence using NLI | `{"claim": "...", "evidence": "..."}` |
| `POST` | `/inference/similarity` | Compute cross-lingual similarity and story matching confidence | `{"text_1": "...", "text_2": "..."}` |

---

## 3. Example Request & Response Payloads

### A. Health Check (`GET /health`)
**Response (`200 OK`)**:
```json
{
  "status": "healthy",
  "project": "NarrativeFlux",
  "version": "1.0.0",
  "models_loaded": true,
  "total_clips_indexed": 72,
  "total_channels": 8,
  "total_events": 10
}
```

### B. Bias Index Scoring (`GET /bias-index`)
**Response (`200 OK`)**:
```json
{
  "formula": "0.7 * (contradicted_claims / total_claims_checked) + 0.3 * (framing_distance_to_baseline_cluster)",
  "explanation": "Calculates composite media bias combining empirical factual veracity with narrative framing divergence.",
  "overall_channel_rankings": [
    {
      "channel": "public_tv",
      "bias_index": 0.109,
      "claim_contradiction_rate": 0.125,
      "framing_distance": 0.0716,
      "total_claims_checked": 8,
      "contradicted_claims": 1,
      "supported_claims": 6,
      "factual_adherence_percent": 75.0
    },
    {
      "channel": "suvarna_news",
      "bias_index": 0.1093,
      "claim_contradiction_rate": 0.125,
      "framing_distance": 0.0727,
      "total_claims_checked": 8,
      "contradicted_claims": 1,
      "supported_claims": 6,
      "factual_adherence_percent": 75.0
    }
  ]
}
```

### C. Live Framing Inference (`POST /inference/framing`)
**Request Body**:
```json
{
  "text": "Finance Minister presents Union Budget with new tax slabs for middle class"
}
```
**Response (`200 OK`)**:
```json
{
  "input_text": "Finance Minister presents Union Budget with new tax slabs for middle class",
  "predicted_framing_event": "Union Budget",
  "event_confidence": 0.9412,
  "predicted_blame_target": "Systemic Inefficiency",
  "blame_confidence": 0.8124,
  "predicted_sympathy_target": "Middle Class Taxpayers",
  "sympathy_confidence": 0.8931
}
```

### D. NLI Claim Verification (`POST /inference/verify-claim`)
**Request Body**:
```json
{
  "claim": "Government announces complete exemption on income up to 7 lakh",
  "evidence": "PIB confirms tax rebate under new regime makes income up to 7 lakh tax free"
}
```
**Response (`200 OK`)**:
```json
{
  "claim": "Government announces complete exemption on income up to 7 lakh",
  "evidence_context": "PIB confirms tax rebate under new regime makes income up to 7 lakh tax free",
  "verdict": "supported",
  "confidence": 0.9984,
  "class_probabilities": {
    "supported": 0.9984,
    "contradicted": 0.0011,
    "unverifiable": 0.0005
  }
}
```

### E. Cross-Lingual Story Similarity (`POST /inference/similarity`)
**Request Body**:
```json
{
  "text_1": "Heavy rains flood Bengaluru roads disrupting traffic across Whitefield",
  "text_2": "ಬೆಂಗಳೂರಿನಲ್ಲಿ ಭಾರಿ ಮಳೆ ವೈಟ್‌ಫೀಲ್ಡ್ ರಸ್ತೆಗಳು ಜಲಾವೃತ ಸಂಚಾರ ಅಸ್ತವ್ಯಸ್ತ"
}
```
**Response (`200 OK`)**:
```json
{
  "text_1": "Heavy rains flood Bengaluru roads disrupting traffic across Whitefield",
  "text_2": "ಬೆಂಗಳೂರಿನಲ್ಲಿ ಭಾರಿ ಮಳೆ ವೈಟ್‌ಫೀಲ್ಡ್ ರಸ್ತೆಗಳು ಜಲಾವೃತ ಸಂಚಾರ ಅಸ್ತವ್ಯಸ್ತ",
  "cosine_similarity": 0.8360,
  "is_same_story": true,
  "match_confidence": 0.8360
}
```

---

## 4. How to Run the Server

To launch the FastAPI backend server:
```bash
python backend/run_server.py
```
Or with Uvicorn:
```bash
uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 --reload
```
Interactive Swagger API documentation will be available at `http://127.0.0.1:8000/docs` and Redoc at `http://127.0.0.1:8000/redoc`.

---

## 5. Automated Verification Results

All endpoints have been validated with the automated test suite in [`backend/test_api.py`](file:///C:/Users/Pragna/.gemini/antigravity/scratch/narrativeflux/backend/test_api.py):
- `GET /` -> `PASS`
- `GET /health` -> `PASS` (72 clips indexed, 8 channels, 10 events)
- `GET /events` & `GET /events/{event_name}` -> `PASS`
- `GET /channels` & `GET /channels/{channel_id}` -> `PASS`
- `GET /bias-index` -> `PASS`
- `GET /clusters` -> `PASS`
- `GET /fact-checks` & `GET /fact-checks/{clip_id}` -> `PASS`
- `GET /timeline` -> `PASS`
- `GET /graph` -> `PASS` (68 nodes, 288 filtered/relational edges)
- `POST /inference/framing` -> `PASS`
- `POST /inference/verify-claim` -> `PASS`
- `POST /inference/similarity` -> `PASS`
