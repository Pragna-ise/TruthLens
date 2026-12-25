"""
TruthLens 2.0 Comprehensive Automated Test Suite (Part 14)
----------------------------------------------------------
Covers:
- Claim extraction (factual, opinion, prediction, question, satire, entities)
- Language detection & normalization (EN, KN, mixed, Kannada digits)
- Hybrid evidence retrieval, relevance thresholds, and zero-fallback abstention
- Evidence deduplication & source independence lineage tracking
- Contradiction, numerical discrepancy, polarity inversion, and supported claims
- Model unavailable states (no fixed 0.92 fallbacks)
- URL validation & SSRF protection
- Image, Audio, and Video upload validation, magic bytes, real OpenCV/librosa processing, and job polling
- English & Kannada end-to-end workflows + Cross-Lingual Consistency comparison
- Relational database persistence, pagination, search, shareable JSON/Markdown reports, human reviews, auth, and security headers
"""

from __future__ import annotations

import io
import math
import struct
import sys
import tempfile
import wave
from pathlib import Path

import cv2
import numpy as np
import pytest
from fastapi.testclient import TestClient
from PIL import Image

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.app.db.database import TruthLensDatabase
from backend.app.main import app
from backend.app.services.claim_service import claim_service
from backend.app.services.evidence_ranking_service import evidence_ranking_service
from backend.app.services.evidence_retrieval_service import evidence_retrieval_service
from backend.app.services.history_service import history_service
from backend.app.services.inference_service import inference_service
from backend.app.services.multilingual_service import multilingual_service
from backend.app.services.report_service import report_service
from backend.app.services.source_validation_service import source_validation_service
from backend.app.api.v1.endpoints import auth as auth_ep


@pytest.fixture(scope="module")
def isolated_db():
    """Use a fresh temporary SQLite DB for tests so production data is never polluted."""
    with tempfile.TemporaryDirectory(prefix="tl_test_db_") as tmpdir:
        db_file = Path(tmpdir) / "test_truthlens.db"
        test_db = TruthLensDatabase(f"sqlite:///{db_file.as_posix()}")
        orig_hist_db = history_service.db
        orig_rep_db = report_service.db
        orig_auth_db = auth_ep.db
        history_service.db = test_db
        report_service.db = test_db
        auth_ep.db = test_db
        try:
            yield test_db
        finally:
            history_service.db = orig_hist_db
            report_service.db = orig_rep_db
            auth_ep.db = orig_auth_db


@pytest.fixture(scope="module")
def client(isolated_db):
    return TestClient(app)


# ---------------------------------------------------------------------------
# 1. Language Detection & Claim Extraction
# ---------------------------------------------------------------------------

def test_language_detection_english_kannada_mixed():
    en = multilingual_service.detect_language("The Union Budget allocated Rs 11.11 lakh crore for capital expenditure.")
    assert en["code"] == "en" and en["confidence"] > 0.8

    kn = multilingual_service.detect_language("ಕೇಂದ್ರ ಬಜೆಟ್‌ನಲ್ಲಿ ಬಂಡವಾಳ ವೆಚ್ಚಕ್ಕಾಗಿ ೧೧.೧೧ ಲಕ್ಷ ಕೋಟಿ ಮೀಸಲಿಡಲಾಗಿದೆ.")
    assert kn["code"] == "kn" and kn["kannada_ratio"] > 0.7

    mixed = multilingual_service.detect_language("Bengaluru water crisis ಬೆಂಗಳೂರಿನಲ್ಲಿ ಕುಡಿಯುವ ನೀರಿನ ಬಿಕ್ಕಟ್ಟು ತೀವ್ರವಾಗಿದೆ")
    assert mixed["code"] == "mixed" and mixed["is_code_switched"] is True

    # Kannada digit normalization
    assert "11.11" in multilingual_service.normalize_text("೧೧.೧೧ ಲಕ್ಷ ಕೋಟಿ")


def test_claim_extraction_separates_non_factual_types():
    op = claim_service.extract_claims("I think this policy is the worst and most unfair decision ever.")
    assert op["claims"][0]["statement_type"] == "opinion"
    assert op["claims"][0]["is_checkable"] is False

    q = claim_service.extract_claims("Did the ministry announce a new railway budget yesterday?")
    assert q["claims"][0]["statement_type"] == "question"
    assert q["claims"][0]["is_checkable"] is False

    sat = claim_service.extract_claims("#satire Breaking: Moon officially declared part of Bengaluru tech park.")
    assert sat["claims"][0]["statement_type"] == "satire"
    assert sat["claims"][0]["is_checkable"] is False

    pred = claim_service.extract_claims("Inflation will soon collapse by next year in the coming months.")
    assert pred["claims"][0]["statement_type"] == "prediction"
    assert pred["claims"][0]["is_checkable"] is False

    fact = claim_service.extract_claims("The Union Budget 2024 allocated Rs 11.11 lakh crore for capital expenditure in India.")
    assert fact["claims"][0]["statement_type"] == "factual_claim"
    assert fact["claims"][0]["is_checkable"] is True
    assert "India" in fact["claims"][0]["entities"]["locations"]
    assert any("11.11" in q for q in fact["claims"][0]["entities"]["quantities"])


# ---------------------------------------------------------------------------
# 2. Retrieval, Relevance Thresholds, Source Independence & Abstention
# ---------------------------------------------------------------------------

def test_retrieval_and_relevance_threshold_rejects_unrelated_claims():
    unrelated = "Purple luminescent dolphins were filmed building pyramids on Jupiter in 2099."
    ret = evidence_retrieval_service.retrieve_candidates(unrelated, top_k=10, use_dense=False)
    ranked = evidence_ranking_service.rerank(unrelated, claim_service.extract_entities(unrelated), ret["candidates"])
    assert len(ranked["relevant_passages"]) == 0
    assert ranked["rejected_below_threshold"] == len(ret["candidates"])


def test_source_independence_deduplicates_shared_lineage():
    passages = [
        {
            "passage_id": "P1",
            "publisher": "PTI",
            "source_url": "https://ptinews.com/story/budget-2024",
            "document_ref": "WIRE-PTI-2024-001",
            "related_event": "Union Budget",
            "excerpt": "Finance Minister presents Union Budget 2024-25 with capital expenditure outlay pegged at Rs 11.11 lakh crore.",
        },
        {
            "passage_id": "P2",
            "publisher": "Syndicated Mirror",
            "source_url": "https://mirror.example/budget-2024",
            "document_ref": "MIRROR-001",
            "related_event": "Union Budget",
            "excerpt": "Finance Minister presents Union Budget 2024-25 with capital expenditure outlay pegged at Rs 11.11 lakh crore.",
        },
        {
            "passage_id": "P3",
            "publisher": "BOOM Live",
            "source_url": "https://boomlive.in/fact-check/different-source",
            "document_ref": "BOOM-2024-10",
            "related_event": "NEET UG",
            "excerpt": "Independent analysis confirms NEET UG question paper claim circulated online was altered.",
        },
    ]
    annotated, summary = source_validation_service.assess_evidence_independence(passages)
    assert summary["independent_source_clusters"] == 2
    assert summary["duplicated_or_dependent_passages"] == 1
    assert annotated[0]["is_independent_source"] is True
    assert annotated[1]["is_independent_source"] is False
    assert annotated[2]["is_independent_source"] is True


# ---------------------------------------------------------------------------
# 3. Core Verification API (Supported, Contradicted, Abstention, Kannada, Conflict Graph)
# ---------------------------------------------------------------------------

def test_verify_contradicted_claim_and_persistence(client):
    resp = client.post(
        "/api/v1/verify/claim",
        json={
            "text": "The Central Government has introduced an 18% GST on all savings account interest and retirement pensions in Union Budget.",
            "language": "en",
        },
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["overall_verdict"] == "CONTRADICTED"
    assert len(data["contradicting_sources"]) >= 1
    assert data["uncertainty"]["calibrated_probability_available"] is False
    assert data["conflict_graph"]["has_meaningful_graph"] is True
    assert data["share_token"]

    # Retrieve persisted investigation by ID
    inv_id = data["investigation_id"]
    get_resp = client.get(f"/api/v1/investigations/{inv_id}")
    assert get_resp.status_code == 200
    assert get_resp.json()["investigation_id"] == inv_id

    # Retrieve shareable report (JSON & Markdown)
    tok = data["share_token"]
    rep_json = client.get(f"/api/v1/reports/{tok}?format=json")
    assert rep_json.status_code == 200
    assert rep_json.json()["investigation"]["overall_verdict"] == "CONTRADICTED"

    rep_md = client.get(f"/api/v1/reports/{tok}?format=markdown")
    assert rep_md.status_code == 200
    assert "TruthLens Verification Report" in rep_md.text
    assert "CONTRADICTED" in rep_md.text


def test_verify_supported_claim(client):
    resp = client.post(
        "/api/v1/verify/claim",
        json={
            "text": "Finance Minister presented Union Budget 2024-25 with capital expenditure outlay pegged at Rs 11.11 lakh crore.",
            "language": "en",
        },
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["overall_verdict"] == "SUPPORTED"
    assert len(data["supporting_sources"]) >= 1
    assert len(data["contradicting_sources"]) == 0


def test_verify_insufficient_evidence_abstains_honestly(client):
    resp = client.post(
        "/api/v1/verify/claim",
        json={
            "text": "A submarine made of bamboo crossed the Arctic Ocean nonstop in November 2026.",
            "language": "auto",
        },
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["overall_verdict"] == "INSUFFICIENT_EVIDENCE"
    assert data["claims"][0]["sufficiency"]["abstained"] is True
    assert len(data["supporting_sources"]) == 0
    assert len(data["contradicting_sources"]) == 0
    assert data["conflict_graph"]["has_meaningful_graph"] is False


def test_verify_opinion_and_satire_verdicts(client):
    r_op = client.post(
        "/api/v1/verify/claim",
        json={"text": "I believe this budget is the worst and most disgraceful plan ever.", "save_to_history": False},
    )
    assert r_op.status_code == 200
    assert r_op.json()["overall_verdict"] == "OPINION_OR_NON_FACTUAL"

    r_sat = client.post(
        "/api/v1/verify/claim",
        json={"text": "Satire: Parliament votes to rename Monday to Second Sunday.", "save_to_history": False},
    )
    assert r_sat.status_code == 200
    assert r_sat.json()["overall_verdict"] == "SATIRE_OR_PARODY"


def test_kannada_cross_lingual_verification(client):
    resp = client.post(
        "/api/v1/verify/claim",
        json={
            "text": "ಕೇಂದ್ರ ಬಜೆಟ್‌ನಲ್ಲಿ ಎಲ್ಲಾ ಉಳಿತಾಯ ಖಾತೆ ಬಡ್ಡಿ ಮತ್ತು ಪಿಂಚಣಿ ಮೇಲೆ 18% ಜಿಎಸ್‌ಟಿ ವಿಧಿಸಲಾಗಿದೆ.",
            "language": "kn",
        },
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["detected_language"]["code"] == "kn"
    assert data["overall_verdict"] == "CONTRADICTED"
    assert "ತೀರ್ಮಾನ" in data["reasoning_summary_kn"]
    assert len(data["contradicting_sources"]) >= 1


def test_cross_lingual_news_comparison_factual_vs_consistent(client):
    # Consistent EN vs KN reports
    r_same = client.post(
        "/api/v1/compare",
        json={
            "text_a": "Union Budget 2024 allocated Rs 11.11 lakh crore for capital expenditure.",
            "text_b": "ಕೇಂದ್ರ ಬಜೆಟ್ 2024 ರಲ್ಲಿ ಬಂಡವಾಳ ವೆಚ್ಚಕ್ಕಾಗಿ ರೂ 11.11 ಲಕ್ಷ ಕೋಟಿ ಮೀಸಲಿಡಲಾಗಿದೆ.",
            "label_a": "English Wire",
            "label_b": "Kannada Broadcast",
        },
    )
    assert r_same.status_code == 200
    d_same = r_same.json()
    assert d_same["same_topic_aligned"] is True
    assert d_same["consistency_status"] in ("CONSISTENT", "CONTEXTUAL_OR_EDITORIAL_DIFFERENCE")
    assert "11.11" in d_same["alignment_metrics"]["shared_numbers"]
    assert len(d_same["factual_differences"]) == 0

    # Factual numerical discrepancy EN vs KN
    r_diff = client.post(
        "/api/v1/compare",
        json={
            "text_a": "Union Budget 2024 allocated Rs 11.11 lakh crore for capital expenditure.",
            "text_b": "ಕೇಂದ್ರ ಬಜೆಟ್ 2024 ರಲ್ಲಿ ಬಂಡವಾಳ ವೆಚ್ಚಕ್ಕಾಗಿ ರೂ 45.50 ಲಕ್ಷ ಕೋಟಿ ಮೀಸಲಿಡಲಾಗಿದೆ.",
        },
    )
    assert r_diff.status_code == 200
    assert r_diff.json()["consistency_status"] == "FACTUAL_DISCREPANCY_DETECTED"
    assert any(d["type"] == "numerical_discrepancy" for d in r_diff.json()["factual_differences"])


# ---------------------------------------------------------------------------
# 4. Model Unavailable Handling (No Fabricated 0.92 Fallbacks)
# ---------------------------------------------------------------------------

def test_model_unavailable_returns_structured_503_not_fabricated_verdict(client):
    # Force unavailable state safely and test endpoint response
    orig_avail = inference_service.statuses["claim_verifier"].available
    orig_head = inference_service._claim_head
    orig_attempted = inference_service._initialized_attempted
    try:
        inference_service._initialized_attempted = True
        inference_service.statuses["claim_verifier"].available = False
        inference_service._claim_head = None

        res = inference_service.verify_claim("test claim", "test evidence")
        assert res["available"] is False
        assert res["status"] == "model_unavailable"
        assert "confidence" not in res

        http_res = client.post("/api/v1/inference/verify-claim", json={"claim": "Test claim", "evidence": "Test evidence"})
        assert http_res.status_code == 503
        assert http_res.json()["message"]["status"] == "model_unavailable"
    finally:
        inference_service.statuses["claim_verifier"].available = orig_avail
        inference_service._claim_head = orig_head
        inference_service._initialized_attempted = orig_attempted


# ---------------------------------------------------------------------------
# 5. Security: SSRF, Invalid URLs, Headers, CORS, Validation, Auth
# ---------------------------------------------------------------------------

@pytest.mark.parametrize(
    "bad_url",
    [
        "http://127.0.0.1:8000/health",
        "http://localhost/admin",
        "http://169.254.169.254/latest/meta-data/",
        "http://10.0.0.5/internal",
        "file:///etc/passwd",
        "ftp://example.com/file.txt",
        "http://user:pass@example.com/news",
    ],
)
def test_ssrf_and_invalid_urls_rejected(client, bad_url):
    resp = client.post("/api/v1/verify/url", json={"url": bad_url})
    assert resp.status_code == 400


def test_security_headers_and_health_reporting(client):
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.headers.get("x-content-type-options") == "nosniff"
    assert resp.headers.get("x-frame-options") == "DENY"
    body = resp.json()
    assert body["status"] == "healthy"
    assert body["database"]["tables_count"] >= 30
    assert body["evidence_corpus_passages"] >= 30


def test_auth_register_login_me_and_human_review(client):
    reg = client.post(
        "/api/v1/auth/register",
        json={"email": "reviewer@example.org", "full_name": "Test Reviewer", "password": "StrongPassword123!"},
    )
    assert reg.status_code == 201
    token = reg.json()["access_token"]

    # Duplicate email -> 409
    dup = client.post(
        "/api/v1/auth/register",
        json={"email": "reviewer@example.org", "full_name": "Dup", "password": "StrongPassword123!"},
    )
    assert dup.status_code == 409

    # Wrong password -> 401
    bad_login = client.post(
        "/api/v1/auth/login",
        json={"email": "reviewer@example.org", "password": "WrongPassword"},
    )
    assert bad_login.status_code == 401

    # Valid login & /me
    login = client.post(
        "/api/v1/auth/login",
        json={"email": "reviewer@example.org", "password": "StrongPassword123!"},
    )
    assert login.status_code == 200
    me = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.json()["email"] == "reviewer@example.org"

    # Unauthenticated /me -> 401
    assert client.get("/api/v1/auth/me").status_code == 401


# ---------------------------------------------------------------------------
# 6. Multimodal Uploads (Image, Audio, Video + Invalid File Rejection + Jobs)
# ---------------------------------------------------------------------------

def test_image_upload_valid_and_invalid_magic_bytes(client):
    # Valid PNG generated in memory
    img = Image.new("RGB", (320, 180), color=(240, 245, 250))
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    buf.seek(0)

    resp = client.post(
        "/api/v1/media/image",
        files={"file": ("headline.png", buf.getvalue(), "image/png")},
        data={"caption": "Finance Minister presented Union Budget 2024-25 with capital expenditure outlay pegged at Rs 11.11 lakh crore."},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["modality"] == "image"
    assert body["visual_metrics"]["width"] == 320
    assert body["visual_metrics"]["height"] == 180
    assert body["verification"]["overall_verdict"] == "SUPPORTED"

    # Fake PNG (plain text disguised with .png extension) -> MUST REJECT 400
    bad = client.post(
        "/api/v1/media/image",
        files={"file": ("evil.png", b"this is not a real png file", "image/png")},
    )
    assert bad.status_code == 400

    # Disallowed extension -> MUST REJECT 400
    bad_ext = client.post(
        "/api/v1/media/image",
        files={"file": ("payload.exe", b"MZ\x90\x00", "application/octet-stream")},
    )
    assert bad_ext.status_code == 400


def test_audio_upload_real_librosa_prosody_and_verification(client):
    # Generate a real 1.5s 440Hz sine-wave WAV in memory
    sr = 16000
    duration = 1.5
    n_samples = int(sr * duration)
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        frames = bytearray()
        for i in range(n_samples):
            val = int(12000 * math.sin(2.0 * math.pi * 220.0 * (i / sr)))
            frames.extend(struct.pack("<h", val))
        wf.writeframes(bytes(frames))
    buf.seek(0)

    resp = client.post(
        "/api/v1/media/audio",
        files={"file": ("clip.wav", buf.getvalue(), "audio/wav")},
        data={"transcript": "The Central Government introduced an 18% GST on all savings account interest and retirement pensions in Union Budget."},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["modality"] == "audio"
    assert body["acoustic_prosody"]["available"] is True
    assert 1.4 <= body["acoustic_prosody"]["duration_seconds"] <= 1.6
    assert body["verification"]["overall_verdict"] == "CONTRADICTED"


def test_video_upload_real_opencv_sampling_and_job_queue(client):
    # Generate a genuine tiny MP4 video using OpenCV
    with tempfile.TemporaryDirectory(prefix="tl_vid_test_") as tmpdir:
        vid_path = Path(tmpdir) / "sample.mp4"
        fourcc = cv2.VideoWriter_fourcc(*"mp4v")
        writer = cv2.VideoWriter(str(vid_path), fourcc, 10.0, (160, 120))
        for i in range(15):
            frame = np.full((120, 160, 3), fill_value=(i * 15) % 255, dtype=np.uint8)
            writer.write(frame)
        writer.release()
        vid_bytes = vid_path.read_bytes()

    resp = client.post(
        "/api/v1/media/video?sync=true",
        files={"file": ("broadcast.mp4", vid_bytes, "video/mp4")},
        data={
            "transcript": "Finance Minister presents Union Budget 2024-25; Capex outlay pegged at Rs 11.11 lakh crore.",
            "on_screen_text": "UNION BUDGET 2024: RS 11.11 LAKH CRORE CAPEX OUTLAY",
        },
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "completed"
    job_id = body["job_id"]
    res = body["result"]
    assert res["video_metrics"]["total_frames"] == 15
    assert 1 <= res["keyframe_sampling"]["frames_inspected"] <= 8
    assert res["spoken_vs_visual_comparison"]["same_topic_aligned"] is True
    assert res["verification"]["overall_verdict"] == "SUPPORTED"

    # Poll persisted job record
    job_resp = client.get(f"/api/v1/jobs/{job_id}")
    assert job_resp.status_code == 200
    assert job_resp.json()["status"] == "completed"


# ---------------------------------------------------------------------------
# 7. History Pagination, Search, Human Review & Deletion
# ---------------------------------------------------------------------------

def test_history_pagination_search_reviews_and_delete(client):
    hist = client.get("/api/v1/history?page=1&page_size=5&search=Union%20Budget")
    assert hist.status_code == 200
    hdata = hist.json()
    assert hdata["total"] >= 1
    first_id = hdata["items"][0]["id"]

    # Add human review
    rev = client.post(
        f"/api/v1/investigations/{first_id}/reviews",
        json={
            "reviewer_name": "Editorial Auditor",
            "assessed_verdict": "SUPPORTED",
            "notes": "Cross-checked directly against Union Budget speech document.",
        },
    )
    assert rev.status_code == 201
    inv = client.get(f"/api/v1/investigations/{first_id}").json()
    assert len(inv["human_reviews"]) >= 1

    # Delete persisted investigation
    del_resp = client.delete(f"/api/v1/history/{first_id}")
    assert del_resp.status_code == 200
    assert client.get(f"/api/v1/investigations/{first_id}").status_code == 404
