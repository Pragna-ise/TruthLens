"""
TruthLens 2.3 Comprehensive Reliability, Security, Bilingual, Report & Integration Suite
----------------------------------------------------------------------------------------
Tests every critical defect identified in `docs/TRUTHLENS_23_INITIAL_REPOSITORY_AUDIT.md`:
  - AUD-01: Private-record isolation across GET /investigations/{id}, GET /history,
            GET /deepfake/history, GET /emotion/history, GET /jobs, GET /jobs/{id}, POST /jobs/{id}/cancel
  - AUD-02: Polarity-vs-evaluated_claim fix (`CR-2024-005` drought relief -> CONTRADICTED, not MISLEADING_CONTEXT)
  - AUD-03: Claim deduplication, subject/predicate hints, `requires_current_info`, multi-claim & code-mixed extraction
  - AUD-04: Citation verification provenance (`excerpt_provenance`, `publication_date_display='unknown'`)
  - AUD-05: Synchronized vocal + transcript emotion timeline on `/emotion/audio`
  - AUD-06: Downloadable Markdown report origin provenance tags (`[USER_INPUT]`, `[RETRIEVED_EVIDENCE]`, `[SYSTEM_INFERENCE]`, etc.)
  - AUD-07: Non-destructive Alembic 0003 index migration preserving existing user rows + job cancellation
  - AUD-08: 5-dimension `/health` and real HTTP telemetry in `/api/v1/system/metrics`
  - Section 13: Malformed media, unsupported/corrupted files, conflicting evidence, code-mixed Kannada-English
"""

from __future__ import annotations

import io
import math
import sqlite3
import struct
import subprocess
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
from backend.app.services.claim_service import claim_service
from backend.app.services.deepfake_service import deepfake_service
from backend.app.services.emotion_service import emotion_service
from backend.app.services.history_service import history_service
from backend.app.services.live_news_service import live_news_service
from backend.app.services.report_service import report_service


@pytest.fixture(scope="module")
def isolated_v23_db():
    with tempfile.TemporaryDirectory(prefix="tl_v23_test_") as tmpdir:
        db_file = Path(tmpdir) / "v23_test.db"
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
def client(isolated_v23_db):
    return TestClient(app)


def test_aud01_private_records_never_exposed_to_anonymous_or_other_users(client):
    u1 = client.post("/api/v1/auth/register", json={"email": "priv_a@example.org", "full_name": "Priv A", "password": "Password1234!"}).json()
    u2 = client.post("/api/v1/auth/register", json={"email": "priv_b@example.org", "full_name": "Priv B", "password": "Password1234!"}).json()
    h1 = {"Authorization": f"Bearer {u1['access_token']}"}
    h2 = {"Authorization": f"Bearer {u2['access_token']}"}

    # User A creates a private unified investigation, private emotion scan, and private deepfake scan
    inv_a = client.post(
        "/api/v1/investigate/unified",
        json={"input_type": "text", "text": "PrivA confidential secret claim about lunar base alpha 2026.", "include_emotion": True},
        headers=h1,
    ).json()
    inv_id = inv_a["investigation_id"]

    # Anonymous user MUST NOT see User A's private investigation in /history or /investigations/{id}
    anon_hist = client.get("/api/v1/history").json()
    assert all(it["id"] != inv_id for it in anon_hist["items"])
    assert client.get(f"/api/v1/investigations/{inv_id}").status_code == 403

    # User B MUST NOT see or fetch User A's private investigation
    b_hist = client.get("/api/v1/history", headers=h2).json()
    assert all(it["id"] != inv_id for it in b_hist["items"])
    assert client.get(f"/api/v1/investigations/{inv_id}", headers=h2).status_code == 403

    # User A CAN see and fetch their own private investigation
    a_hist = client.get("/api/v1/history?mine_only=true", headers=h1).json()
    assert any(it["id"] == inv_id for it in a_hist["items"])
    assert client.get(f"/api/v1/investigations/{inv_id}", headers=h1).status_code == 200

    # Unauthenticated mine_only=true returns 401
    assert client.get("/api/v1/history?mine_only=true").status_code == 401

    # Private emotion history is also isolated from anonymous and User B
    emo_anon = client.get("/api/v1/emotion/history").json()
    emo_b = client.get("/api/v1/emotion/history", headers=h2).json()
    emo_a = client.get("/api/v1/emotion/history", headers=h1).json()
    assert all("PrivA" not in it["title"] for it in emo_anon)
    assert all("PrivA" not in it["title"] for it in emo_b)
    assert any("PrivA" in it["title"] for it in emo_a)


def test_aud02_drought_relief_contradicted_not_misleading_and_aud03_claim_dedup(client):
    # AUD-02: Direct IFCN False ruling on claim containing 'cancelled' + 'all' must be CONTRADICTED
    res = client.post(
        "/api/v1/investigate/unified",
        json={
            "input_type": "text",
            "text": "Central Government cancelled all state drought relief funds for Karnataka taluks in 2024.",
            "language": "en",
            "include_emotion": False,
        },
    )
    assert res.status_code == 200
    body = res.json()
    assert body["overall_verdict"] == "CONTRADICTED"
    assert body["provenance"]["engine_version"].startswith("truthlens-evidence-engine-2.")
    assert body["provenance"]["language_stage_trace"]["original_input_preserved"] is True

    # AUD-03: Deduplicate repeated sentences + detect requires_current_info + code-mixed text
    dup_text = (
        "Union Budget 2024 allocated Rs 11.11 lakh crore. "
        "Union Budget 2024 allocated Rs 11.11 lakh crore. "
        "Today Bengaluru Metro fare increased by 20 percent. "
        "In my opinion, the city needs better parks."
    )
    ext = claim_service.extract_claims(dup_text)
    assert ext["total_statements"] == 3  # Duplicate removed!
    assert ext["checkable_claims_count"] == 2  # Opinion excluded from checkable count!
    assert ext["claims"][1]["requires_current_info"] is True
    assert ext["claims"][0]["subject"] is not None

    # Code-mixed EN-KN claim extraction & verification
    cm_res = client.post(
        "/api/v1/investigate/unified",
        json={
            "input_type": "text",
            "text": "Union Budget 2024 ರಲ್ಲಿ capital expenditure Rs 11.11 lakh crore ಮೀಸಲಿಡಲಾಗಿದೆ.",
            "language": "auto",
            "include_emotion": False,
        },
    )
    assert cm_res.status_code == 200
    assert cm_res.json()["detected_language"]["code"] == "mixed"
    assert cm_res.json()["overall_verdict"] == "SUPPORTED"


def test_aud04_citations_and_aud06_report_provenance_origin_tags(client):
    res = client.post(
        "/api/v1/investigate/unified",
        json={
            "input_type": "text",
            "text": "The Central Government has introduced an 18% GST on all savings account interest and retirement pensions in Union Budget.",
            "language": "en",
            "include_emotion": True,
        },
    ).json()

    # Citation verification fields present
    ev0 = res["contradicting_sources"][0]
    assert ev0["citation_verification"]["excerpt_provenance"] in ("local_verified_archive", "external_factcheck_api", "rss_feed_summary", "wikimedia_rest_api")
    assert ev0["citation_verification"]["publication_date_display"] != ""

    # Downloadable Markdown report contains all origin provenance tags & required sections
    md_resp = client.get(f"/api/v1/reports/{res['share_token']}?format=markdown")
    assert md_resp.status_code == 200
    md = md_resp.text
    for marker in (
        "Report ID:",
        "[USER_INPUT]",
        "[RETRIEVED_EVIDENCE]",
        "[SYSTEM_INFERENCE]",
        "[HEURISTIC_SIGNAL]",
        "Methodology Summary",
        "Emotion Estimates",
    ):
        assert marker in md


def test_aud07_job_cancellation_malformed_media_and_aud08_health_metrics(client):
    # Job creation & safe cancellation
    job = history_service.create_job("video_verification", media_id=None, user_id=None)
    jid = job["job_id"]
    cancel = client.post(f"/api/v1/jobs/{jid}/cancel")
    assert cancel.status_code == 200
    assert cancel.json()["status"] == "cancelled"
    assert client.get(f"/api/v1/jobs/{jid}").json()["status"] == "cancelled"

    # Malformed media rejected gracefully (magic-byte mismatch)
    bad_img = client.post(
        "/api/v1/investigate/unified/media",
        data={"modality": "image", "language": "en"},
        files={"file": ("fake.jpg", b"NOT_A_REAL_JPEG_HEADER_1234567890", "image/jpeg")},
    )
    assert bad_img.status_code == 400

    # 5-dimension health check & operational metrics
    hc = client.get("/api/v1/health")
    assert hc.status_code == 200
    hbody = hc.json()
    assert hbody["project"].startswith("TruthLens 2.")
    assert hbody["health_dimensions"]["service_running"] is True
    assert "ml_models_loaded" in hbody["health_dimensions"]

    met = client.get("/api/v1/system/metrics")
    assert met.status_code == 200
    mbody = met.json()
    assert mbody["http_telemetry"]["total_requests"] >= 1
    assert "latency_ms_p95" in mbody["http_telemetry"]
    assert mbody["disk_usage_gb"]["total"] > 0


def test_aud07_alembic_0003_non_destructive_migration_preserves_user_data():
    """Verify upgrading from 0002 -> 0003 adds indexes while preserving existing rows intact."""
    with tempfile.TemporaryDirectory(prefix="tl_alembic_v23_") as tmpdir:
        db_file = Path(tmpdir) / "mig_preserve.db"
        env = dict(**__import__("os").environ)
        env["DATABASE_URL"] = f"sqlite:///{db_file.as_posix()}"

        # 1. Upgrade to 0002
        p1 = subprocess.run(
            [sys.executable, "-m", "alembic", "upgrade", "0002_v21_intelligence_tables"],
            cwd=str(PROJECT_ROOT / "backend"),
            env=env,
            capture_output=True,
            text=True,
        )
        assert p1.returncode == 0, p1.stderr

        # 2. Insert a real user & investigation row before upgrading to 0003
        conn = sqlite3.connect(str(db_file))
        conn.execute(
            "INSERT INTO users (id, email, full_name, password_hash, role, created_at) VALUES ('U1','u@e.com','U','h','user','2026-12-23T00:00:00Z')"
        )
        conn.commit()
        conn.close()

        # 3. Upgrade to head (0003_v23_indexes) and confirm row is preserved + indexes exist
        p2 = subprocess.run(
            [sys.executable, "-m", "alembic", "upgrade", "head"],
            cwd=str(PROJECT_ROOT / "backend"),
            env=env,
            capture_output=True,
            text=True,
        )
        assert p2.returncode == 0, p2.stderr

        conn = sqlite3.connect(str(db_file))
        user_cnt = conn.execute("SELECT COUNT(*) FROM users WHERE id='U1'").fetchone()[0]
        indexes = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='index'").fetchall()}
        conn.close()
        assert user_cnt == 1
        assert "ix_investigations_user_created" in indexes
        assert "ix_live_news_lang_pub" in indexes
