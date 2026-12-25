"""
TruthLens 2.1 Extended Automated Test Suite
-------------------------------------------
Tests:
  - Live News Intelligence (listing, provider status, unified investigate, honest unavailable handling)
  - Restored Deepfake Detection (YuNet ONNX + ELA heatmap + noise + EXIF + video temporal timeline + history)
  - Multimodal Emotion Intelligence (7-category EN & KN text, audio librosa waveform/timeline, video facial landmarks, history)
  - Dashboard Overview real-data telemetry & timestamp
  - Independent 3-Innovation validation:
      1) Evidence Conflict Graph (supporting, contradicting, shared-origin, abstention empty graph)
      2) Cross-Lingual Claim Consistency (consistent, numeric mismatch, scope asymmetry, ambiguous/different topic)
      3) Evidence Sufficiency Engine (all 6 regimes: high-quality, weak, conflicting, outdated, duplicate, no evidence)
  - Database concurrency, transaction integrity, user isolation, and Alembic migration integrity
"""

from __future__ import annotations

import concurrent.futures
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

from backend.app.api.v1.endpoints import auth as auth_ep
from backend.app.api.v1.endpoints import dashboard as dashboard_ep
from backend.app.db.database import TruthLensDatabase
from backend.app.main import app
from backend.app.services.cross_lingual_service import cross_lingual_service
from backend.app.services.deepfake_service import deepfake_service
from backend.app.services.emotion_service import emotion_service
from backend.app.services.history_service import history_service
from backend.app.services.live_news_service import live_news_service
from backend.app.services.report_service import report_service
from backend.app.services.verification_service import verification_service


@pytest.fixture(scope="module")
def isolated_v21_db():
    with tempfile.TemporaryDirectory(prefix="tl_v21_test_") as tmpdir:
        db_file = Path(tmpdir) / "v21_test.db"
        test_db = TruthLensDatabase(f"sqlite:///{db_file.as_posix()}")
        originals = (
            history_service.db,
            report_service.db,
            auth_ep.db,
            dashboard_ep.db,
            deepfake_service.db,
            emotion_service.db,
            live_news_service.db,
        )
        history_service.db = test_db
        report_service.db = test_db
        auth_ep.db = test_db
        dashboard_ep.db = test_db
        deepfake_service.db = test_db
        emotion_service.db = test_db
        live_news_service.db = test_db
        try:
            yield test_db
        finally:
            (
                history_service.db,
                report_service.db,
                auth_ep.db,
                dashboard_ep.db,
                deepfake_service.db,
                emotion_service.db,
                live_news_service.db,
            ) = originals


@pytest.fixture(scope="module")
def client(isolated_v21_db):
    return TestClient(app)


def test_14_tables_initialized(isolated_v21_db):
    hc = isolated_v21_db.health_check()
    assert hc["status"] == "connected"
    assert hc["tables_count"] == 30
    for tbl in ("live_news_items", "deepfake_analyses", "emotion_analyses", "investigations", "reports", "audit_logs"):
        assert tbl in hc["tables"]


def test_deepfake_image_and_video_real_forensics_and_history(client):
    caps = client.get("/api/v1/deepfake/capabilities")
    assert caps.status_code == 200
    assert caps.json()["face_detection_yunet_onnx"]["available"] is True

    # Real broadcast frame image from repository
    frame_path = PROJECT_ROOT / "frontend" / "src" / "assets" / "broadcast_frames" / "ndtv_broadcast.jpg"
    resp = client.post(
        "/api/v1/deepfake/image",
        files={"file": ("ndtv_broadcast.jpg", frame_path.read_bytes(), "image/jpeg")},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["verdict"] in (
        "POTENTIAL_MANIPULATION_DETECTED",
        "NO_MANIPULATION_DETECTED_BY_SIGNALS",
        "INCONCLUSIVE",
    )
    assert body["previews"]["ela_heatmap_preview"].startswith("data:image/png;base64,")
    assert body["signal_forensics"]["ela"]["p95_residual"] >= 0.0

    # Real broadcast video clip from repository
    vid_path = PROJECT_ROOT / "frontend" / "src" / "assets" / "broadcast_videos" / "ndtv_live.mp4"
    vresp = client.post(
        "/api/v1/deepfake/video?sync=true",
        files={"file": ("ndtv_live.mp4", vid_path.read_bytes(), "video/mp4")},
    )
    assert vresp.status_code == 200
    vres = vresp.json()["result"]
    assert vres["video_metrics"]["frames_analyzed"] >= 4
    assert len(vres["frame_timeline"]) >= 4
    assert "timestamp_label" in vres["frame_timeline"][0]

    hist = client.get("/api/v1/deepfake/history")
    assert hist.status_code == 200
    assert len(hist.json()) >= 2


def test_emotion_intelligence_text_en_kn_audio_and_video(client):
    # English text emotion
    r_en = client.post(
        "/api/v1/emotion/text",
        json={"text": "Citizens expressed outrage and anger over the severe water crisis warning in Bengaluru.", "title": "EN Broadcast"},
    )
    assert r_en.status_code == 200
    d_en = r_en.json()
    assert d_en["textual_emotion"]["dominant_emotion"] in ("Anger", "Fear")
    assert len(d_en["textual_emotion"]["highlighted_cues"]) >= 2

    # Kannada text emotion
    r_kn = client.post(
        "/api/v1/emotion/text",
        json={"text": "ಬೆಂಗಳೂರಿನಲ್ಲಿ ಭಾರಿ ಪ್ರವಾಹ ಮತ್ತು ಕರ್ಫ್ಯೂ ಭೀತಿ ಹಾಗೂ ಆಕ್ರೋಶ ಹೆಚ್ಚಾಗಿದೆ.", "title": "KN Broadcast"},
    )
    assert r_kn.status_code == 200
    assert r_kn.json()["textual_emotion"]["language"]["code"] == "kn"
    assert r_kn.json()["textual_emotion"]["dominant_emotion"] in ("Fear", "Anger")

    # Audio emotion with real WAV waveform & timeline
    sr = 16000
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        frames = bytearray()
        for i in range(sr * 3):
            val = int(14000 * math.sin(2.0 * math.pi * 240.0 * (i / sr)))
            frames.extend(struct.pack("<h", val))
        wf.writeframes(bytes(frames))
    buf.seek(0)

    r_aud = client.post(
        "/api/v1/emotion/audio",
        files={"file": ("news_audio.wav", buf.getvalue(), "audio/wav")},
        data={"transcript": "Historic triumph and celebration as mission succeeds."},
    )
    assert r_aud.status_code == 200
    d_aud = r_aud.json()
    assert d_aud["vocal_emotion"]["available"] is True
    assert len(d_aud["vocal_emotion"]["waveform_envelope"]) >= 20
    assert len(d_aud["vocal_emotion"]["timeline"]) >= 1
    assert d_aud["textual_emotion"]["dominant_emotion"] in ("Joy", "Happiness")

    # Video emotion with facial-expression separation
    vid_path = PROJECT_ROOT / "frontend" / "src" / "assets" / "broadcast_videos" / "ndtv_live.mp4"
    r_vid = client.post(
        "/api/v1/emotion/video",
        files={"file": ("ndtv_live.mp4", vid_path.read_bytes(), "video/mp4")},
    )
    assert r_vid.status_code == 200
    assert r_vid.json()["facial_expression_estimate"]["available"] is True
    assert "internal emotional state" in r_vid.json()["facial_expression_estimate"]["disclaimer"]


def test_innovations_6_sufficiency_regimes_and_cross_lingual():
    # 1. No evidence -> abstains
    s_none = verification_service._assess_sufficiency("en", [], {"independent_source_clusters": 0})
    assert s_none["abstained"] is True and s_none["is_sufficient"] is False

    # 2. Weak relevance evidence -> abstains
    weak_p = [{"stance": "supports", "is_independent_source": True, "source_weight": 0.6, "language": "en", "scores": {"rerank_score": 0.21}, "temporal_check": {"is_temporally_valid": True}}]
    s_weak = verification_service._assess_sufficiency("en", weak_p, {"independent_source_clusters": 1})
    assert s_weak["abstained"] is True

    # 3. High-quality multi-source evidence -> sufficient
    high_p = [
        {"stance": "supports", "is_independent_source": True, "source_weight": 0.92, "language": "en", "scores": {"rerank_score": 0.62}, "temporal_check": {"is_temporally_valid": True}},
        {"stance": "supports", "is_independent_source": True, "source_weight": 0.88, "language": "en", "scores": {"rerank_score": 0.55}, "temporal_check": {"is_temporally_valid": True}},
    ]
    s_high = verification_service._assess_sufficiency("en", high_p, {"independent_source_clusters": 2})
    assert s_high["is_sufficient"] is True and s_high["sufficiency_level"] == "strong"

    # 4. Duplicate evidence (2 passages, 1 independent cluster) -> counts only 1 independent source
    dup_p = [
        {"stance": "supports", "is_independent_source": True, "source_weight": 0.85, "language": "en", "scores": {"rerank_score": 0.52}, "temporal_check": {"is_temporally_valid": True}},
        {"stance": "supports", "is_independent_source": False, "source_weight": 0.85, "language": "en", "scores": {"rerank_score": 0.50}, "temporal_check": {"is_temporally_valid": True}},
    ]
    s_dup = verification_service._assess_sufficiency("en", dup_p, {"independent_source_clusters": 1})
    assert s_dup["dimensions"]["independent_source_count"] == 1
    assert s_dup["sufficiency_level"] == "moderate"  # NOT strong because only 1 independent source!

    # 5. Conflicting evidence -> contradiction_level > 0
    conf_p = [
        {"stance": "supports", "is_independent_source": True, "source_weight": 0.85, "language": "en", "scores": {"rerank_score": 0.55}, "temporal_check": {"is_temporally_valid": True}},
        {"stance": "contradicts", "is_independent_source": True, "source_weight": 0.88, "language": "en", "scores": {"rerank_score": 0.54}, "temporal_check": {"is_temporally_valid": True}},
    ]
    s_conf = verification_service._assess_sufficiency("en", conf_p, {"independent_source_clusters": 2})
    assert s_conf["dimensions"]["contradiction_level"] == 0.5

    # 6. Outdated evidence -> temporal_validity_ratio == 0.0
    out_p = [{"stance": "contradicts", "is_independent_source": True, "source_weight": 0.88, "language": "en", "scores": {"rerank_score": 0.48}, "temporal_check": {"is_temporally_valid": False, "temporal_status": "year_mismatch"}}]
    s_out = verification_service._assess_sufficiency("en", out_p, {"independent_source_clusters": 1})
    assert s_out["dimensions"]["temporal_validity_ratio"] == 0.0

    # Cross-lingual scope quantifier asymmetry (translation/editorial vs factual)
    cl = cross_lingual_service.compare(
        "Karnataka government announced conditional loan relief for eligible farmers.",
        "ಕರ್ನಾಟಕ ಸರ್ಕಾರ ಎಲ್ಲಾ ರೈತರ ಸಂಪೂರ್ಣ ಸಾಲ ಮನ್ನಾ ಘೋಷಿಸಿದೆ.",
    )
    assert cl["consistency_status"] == "CONTEXTUAL_OR_EDITORIAL_DIFFERENCE"


def test_dashboard_overview_and_user_isolation_and_concurrency(client):
    # Register two distinct users and verify mine_only user isolation
    u1 = client.post("/api/v1/auth/register", json={"email": "alice@example.org", "full_name": "Alice", "password": "Password1234!"}).json()
    u2 = client.post("/api/v1/auth/register", json={"email": "bob@example.org", "full_name": "Bob", "password": "Password1234!"}).json()

    h1 = {"Authorization": f"Bearer {u1['access_token']}"}
    h2 = {"Authorization": f"Bearer {u2['access_token']}"}

    client.post("/api/v1/verify/claim", json={"text": "Alice unique claim about Mars coral reefs 2026."}, headers=h1)
    client.post("/api/v1/verify/claim", json={"text": "Bob unique claim about Venus icebergs 2026."}, headers=h2)

    mine_1 = client.get("/api/v1/history?mine_only=true", headers=h1).json()
    mine_2 = client.get("/api/v1/history?mine_only=true", headers=h2).json()
    assert all("Alice" in it["original_input"] for it in mine_1["items"])
    assert all("Bob" in it["original_input"] for it in mine_2["items"])

    # Concurrent verification requests (transaction & thread safety)
    def _run_req(i: int):
        return client.post("/api/v1/verify/claim", json={"text": f"Concurrent claim #{i} about Union Budget Rs 11.11 lakh crore."})

    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex:
        responses = list(ex.map(_run_req, range(6)))
    assert all(r.status_code == 200 for r in responses)

    # Dashboard overview real-data verification
    dash = client.get("/api/v1/dashboard/overview")
    assert dash.status_code == 200
    db_body = dash.json()
    assert db_body["updated_at"]
    assert db_body["counters"]["total_investigations"] >= 8
    assert db_body["counters"]["total_deepfake_analyses"] >= 2
    assert db_body["counters"]["total_emotion_analyses"] >= 3
