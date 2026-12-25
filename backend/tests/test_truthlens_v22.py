"""
TruthLens 2.2 Automated Test Suite (Parts B, C, D, E, H)
--------------------------------------------------------
Tests:
  - Unified Start Investigation across text (EN & KN), live news_item, SSRF-rejected url,
    image (OCR + forensic screening + verification), audio (synchronized vocal/text emotion),
    and video (keyframe sampling + temporal forensics + emotion) + complete DB reload
  - Automatic module selection (verifies irrelevant modules are skipped, never wasted)
  - Citation verification metadata & source freshness on retrieved passages
  - Owner-enforced DELETE /api/v1/history/{id} (403 Forbidden across users)
  - Privacy policy, retention cleanup, authenticated right-to-erasure, operational metrics
  - Zero-Docker SQLite online backup integrity check (`scripts/backup_database.py`)
"""

from __future__ import annotations

import io
import math
import struct
import sys
import tempfile
import wave
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.app.api.v1.endpoints import auth as auth_ep
from backend.app.api.v1.endpoints import dashboard as dashboard_ep
from backend.app.db.database import TruthLensDatabase
from backend.app.main import app
from backend.app.services.deepfake_service import deepfake_service
from backend.app.services.emotion_service import emotion_service
from backend.app.services.history_service import history_service
from backend.app.services.live_news_service import live_news_service
from backend.app.services.report_service import report_service
from scripts.backup_database import backup_sqlite


@pytest.fixture(scope="module")
def isolated_v22_db():
    with tempfile.TemporaryDirectory(prefix="tl_v22_test_") as tmpdir:
        db_file = Path(tmpdir) / "v22_test.db"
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
            yield test_db, db_file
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
def client(isolated_v22_db):
    return TestClient(app)


def test_unified_capabilities_and_text_en_kn_routing_and_citations(client):
    caps = client.get("/api/v1/investigate/capabilities")
    assert caps.status_code == 200
    assert set(caps.json()["supported_input_types"]) == {"text", "url", "news_item", "image", "audio", "video"}

    # English text unified investigation
    res = client.post(
        "/api/v1/investigate/unified",
        json={
            "input_type": "text",
            "text": "The Central Government has introduced an 18% GST on all savings account interest and retirement pensions in Union Budget.",
            "language": "en",
            "include_emotion": True,
        },
    )
    assert res.status_code == 200
    body = res.json()
    assert body["overall_verdict"] == "CONTRADICTED"
    assert "image_forensic_screening" in body["unified_sections"]["modules_plan"]["skipped_irrelevant"]
    assert body["unified_sections"]["emotion_analysis"] is not None
    # Verify citation metadata attached to retrieved passages
    first_ev = body["contradicting_sources"][0]
    assert first_ev["citation_verification"]["citation_status"] in ("verified_public_url", "local_archive_reference")
    assert first_ev["citation_verification"]["source_freshness"] in ("recent", "historical", "undated")

    # Reload persisted unified investigation from History endpoint
    reloaded = client.get(f"/api/v1/investigations/{body['investigation_id']}")
    assert reloaded.status_code == 200
    assert reloaded.json()["unified_sections"]["input_type"] == "text"

    # SSRF URL rejected cleanly on unified URL path
    bad_url = client.post(
        "/api/v1/investigate/unified",
        json={"input_type": "url", "url": "http://127.0.0.1:8000/api/v1/health"},
    )
    assert bad_url.status_code == 400


def test_unified_media_image_audio_video_and_aligned_timeline(client):
    # 1. Image unified investigation
    frame_path = PROJECT_ROOT / "frontend" / "src" / "assets" / "broadcast_frames" / "ndtv_broadcast.jpg"
    r_img = client.post(
        "/api/v1/investigate/unified/media",
        data={
            "modality": "image",
            "language": "en",
            "caption_or_transcript": "Union Budget 2024 allocated Rs 11.11 lakh crore for capital expenditure.",
            "include_forensics": "true",
            "include_emotion": "true",
        },
        files={"file": ("ndtv_broadcast.jpg", frame_path.read_bytes(), "image/jpeg")},
    )
    assert r_img.status_code == 200
    d_img = r_img.json()
    assert d_img["unified_sections"]["forensic_screening"] is not None
    assert "whisper_asr" in d_img["unified_sections"]["modules_plan"]["skipped_irrelevant"]

    # 2. Audio unified investigation + aligned timeline unit check
    sr = 16000
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        frames = bytearray()
        for i in range(sr * 3):
            frames.extend(struct.pack("<h", int(12000 * math.sin(2.0 * math.pi * 240.0 * (i / sr)))))
        wf.writeframes(bytes(frames))
    r_aud = client.post(
        "/api/v1/investigate/unified/media",
        data={
            "modality": "audio",
            "language": "en",
            "caption_or_transcript": "The Central Government introduced an 18% GST on savings account interest.",
            "include_emotion": "true",
        },
        files={"file": ("clip.wav", buf.getvalue(), "audio/wav")},
    )
    assert r_aud.status_code == 200
    assert r_aud.json()["unified_sections"]["emotion_analysis"]["vocal_emotion"]["available"] is True

    aligned = emotion_service.align_transcript_with_vocal_timeline(
        [{"start_sec": 0.0, "end_sec": 5.0, "time_range": "00:00–00:05", "emotion": "Neutral"}],
        [{"start_sec": 0.5, "end_sec": 3.5, "text": "Citizens expressed outrage and anger over the water crisis."}],
    )
    assert len(aligned) == 1
    assert aligned[0]["textual_emotion"] in ("Anger", "Fear")
    assert "outrage" in aligned[0]["transcript_excerpt"]

    # 3. Video unified investigation
    vid_path = PROJECT_ROOT / "frontend" / "src" / "assets" / "broadcast_videos" / "ndtv_live.mp4"
    r_vid = client.post(
        "/api/v1/investigate/unified/media",
        data={"modality": "video", "language": "en", "include_forensics": "true", "include_emotion": "true"},
        files={"file": ("ndtv_live.mp4", vid_path.read_bytes(), "video/mp4")},
    )
    assert r_vid.status_code == 200
    d_vid = r_vid.json()
    assert d_vid["unified_sections"]["forensic_screening"]["modality"] == "video"
    assert d_vid["unified_sections"]["extracted_content"]["audio_extraction"]["status"] in ("ok", "no_audio_track", "unavailable", "error")


def test_owner_enforced_delete_and_privacy_retention_and_backup(client, isolated_v22_db):
    _, db_file = isolated_v22_db
    u1 = client.post("/api/v1/auth/register", json={"email": "owner1@example.org", "full_name": "Owner One", "password": "Password1234!"}).json()
    u2 = client.post("/api/v1/auth/register", json={"email": "other2@example.org", "full_name": "Other Two", "password": "Password1234!"}).json()
    h1 = {"Authorization": f"Bearer {u1['access_token']}"}
    h2 = {"Authorization": f"Bearer {u2['access_token']}"}

    inv = client.post(
        "/api/v1/investigate/unified",
        json={"input_type": "text", "text": "Owner One private investigation about solar panels 2026.", "include_emotion": False},
        headers=h1,
    ).json()

    # Cross-user deletion MUST be blocked with 403 Forbidden
    forbidden = client.delete(f"/api/v1/history/{inv['investigation_id']}", headers=h2)
    assert forbidden.status_code == 403

    # Anonymous deletion of user-owned investigation MUST also be blocked with 403
    anon_forbid = client.delete(f"/api/v1/history/{inv['investigation_id']}")
    assert anon_forbid.status_code == 403

    # Owner deletion succeeds
    ok_del = client.delete(f"/api/v1/history/{inv['investigation_id']}", headers=h1)
    assert ok_del.status_code == 200

    # Privacy policy, operational metrics, retention cleanup, and self-erasure
    pol = client.get("/api/v1/privacy/policy")
    assert pol.status_code == 200 and pol.json()["user_access_control"]["owner_enforced_deletion"] is True

    met = client.get("/api/v1/system/metrics")
    assert met.status_code == 200 and len(met.json()["table_row_counts"]) == 14

    clean = client.post("/api/v1/privacy/cleanup?retention_days=30")
    assert clean.status_code == 200

    erased = client.delete("/api/v1/privacy/my-data", headers=h1)
    assert erased.status_code == 200 and erased.json()["user_id"] == u1["user"]["id"]

    # Backup integrity verification
    with tempfile.TemporaryDirectory(prefix="tl_bak_") as bak_dir:
        dest = backup_sqlite(db_file, Path(bak_dir))
        assert dest.exists() and dest.stat().st_size > 0
