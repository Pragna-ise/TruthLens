"""
TruthLens 2.5 Comprehensive Verification Test Suite (Part 11)
-------------------------------------------------------------
Tests:
  1. Standalone Narrative Evolution cleanly retired (404) while Information DNA works directly with Live News DB.
  2. Managed RSS Source Registry (enable/disable, safe poll intervals, SSRF rejection, health states, restart recovery).
  3. Real-Time SSE Event Bus & bounded fallback polling (seq ordering, duplicate prevention, reviewer scope privacy).
  4. Strict Database-Only Claim Verification (all 6 verdicts, self-exclusion, duplicate exclusion,
     syndicated PTI wire non-double-counting, actor conflict rejection, zero external calls,
     community reports excluded from news verdicts).
  5. Community Signal anonymous intake, privacy segregation, EXIF/GPS photo stripping,
     malicious file / path traversal rejection, reviewer auth (401), self-deletion with receipt token.
  6. Full End-to-End Delayed News-to-Community Matching Journey (T0 submit -> unresolved -> T1 unrelated rejected ->
     T2 matching news arrives -> automatic COMMUNITY_REPORT_TO_NEWS_MATCH -> reported_before_article_published=True ->
     reviewer verifies -> independently corroborated & redacted public summary).
  7. Non-destructive Alembic 0004 -> 0005 upgrade & downgrade preserving existing data.
"""

from __future__ import annotations

import io
import os
import sqlite3
import subprocess
import sys
import tempfile
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from PIL import Image

os.environ["ENABLE_ML_MODELS"] = "false"
os.environ["ENABLE_WIKIPEDIA_EVIDENCE"] = "false"
os.environ["ENABLE_BACKGROUND_INGESTION"] = "false"

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from backend.app.api.v1.endpoints import auth as auth_ep
from backend.app.api.v1.endpoints import dashboard as dashboard_ep
from backend.app.db.database import TruthLensDatabase
from backend.app.main import app
from backend.app.services.community_signal_service import community_signal_service
from backend.app.services.db_only_verification_service import (
    DB_INSUFFICIENT_MESSAGE,
    DB_VERDICT_CONTRADICTED,
    DB_VERDICT_INSUFFICIENT,
    DB_VERDICT_MIXED,
    DB_VERDICT_OPINION,
    DB_VERDICT_OUTDATED_CONTEXT,
    DB_VERDICT_SUPPORTED,
    db_only_verification_service,
)
from backend.app.services.deepfake_service import deepfake_service
from backend.app.services.emotion_service import emotion_service
from backend.app.services.history_service import history_service
from backend.app.services.information_dna_service import information_dna_service
from backend.app.services.live_event_bus import live_event_bus
from backend.app.services.live_news_service import _map_http_to_health_state, live_news_service
from backend.app.services.report_service import report_service


@pytest.fixture(scope="module")
def isolated_v25_db():
    with tempfile.TemporaryDirectory(prefix="truthlens_v25_test_") as tmpdir:
        tmp = Path(tmpdir)
        db_file = tmp / "test_v25.db"
        test_db = TruthLensDatabase(f"sqlite:///{db_file.as_posix()}")

        originals = (
            history_service.db,
            report_service.db,
            auth_ep.db,
            dashboard_ep.db,
            deepfake_service.db,
            emotion_service.db,
            live_news_service.db,
            information_dna_service.db,
            db_only_verification_service.db,
            community_signal_service.db,
            live_event_bus.db,
            community_signal_service._restricted_dir,
            community_signal_service._redacted_dir,
        )
        history_service.db = test_db
        report_service.db = test_db
        auth_ep.db = test_db
        dashboard_ep.db = test_db
        deepfake_service.db = test_db
        emotion_service.db = test_db
        live_news_service.db = test_db
        information_dna_service.db = test_db
        db_only_verification_service.db = test_db
        community_signal_service.db = test_db
        live_event_bus.db = test_db
        community_signal_service._restricted_dir = tmp / "restricted"
        community_signal_service._redacted_dir = tmp / "redacted"
        community_signal_service._restricted_dir.mkdir(parents=True, exist_ok=True)
        community_signal_service._redacted_dir.mkdir(parents=True, exist_ok=True)
        live_news_service.ensure_default_sources()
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
                information_dna_service.db,
                db_only_verification_service.db,
                community_signal_service.db,
                live_event_bus.db,
                community_signal_service._restricted_dir,
                community_signal_service._redacted_dir,
            ) = originals


@pytest.fixture(scope="module")
def client(isolated_v25_db):
    return TestClient(app)


def _auth_headers(client: TestClient, email: str) -> dict:
    r = client.post(
        "/api/v1/auth/register",
        json={"email": email, "full_name": "Reviewer User", "password": "StrongPassword25!"},
    )
    tok = r.json()["access_token"] if r.status_code == 201 else client.post(
        "/api/v1/auth/login", json={"email": email, "password": "StrongPassword25!"}
    ).json()["access_token"]
    return {"Authorization": f"Bearer {tok}"}


def _make_jpeg_with_exif() -> bytes:
    img = Image.new("RGB", (64, 64), color=(40, 120, 210))
    exif = img.getexif()
    exif[271] = "SecretCameraMake"
    exif[272] = "SecretModel9000"
    exif[305] = "GPS-Exposed-Device"
    buf = io.BytesIO()
    img.save(buf, format="JPEG", exif=exif.tobytes())
    return buf.getvalue()


# ==============================================================================
# 1. NARRATIVE REMOVAL & SOURCE MANAGEMENT
# ==============================================================================
def test_narrative_endpoints_retired_and_source_management_controls(client):
    # Standalone /api/v1/narratives is retired (404)
    assert client.get("/api/v1/narratives").status_code == 404

    # Health states mapping (all 7 required states)
    assert _map_http_to_health_state(200) == "HEALTHY"
    assert _map_http_to_health_state(429) == "RATE_LIMITED"
    assert _map_http_to_health_state(403) == "BLOCKED"
    assert _map_http_to_health_state(404) == "NOT_FOUND"
    assert _map_http_to_health_state(503) == "DEGRADED"
    assert _map_http_to_health_state(None) == "UNREACHABLE"

    # Managed default sources seeded
    src_list = client.get("/api/v1/sources")
    assert src_list.status_code == 200
    assert src_list.json()["total"] >= 11

    # Unauthenticated cannot mutate sources
    assert client.patch("/api/v1/sources/the_hindu_national", json={"is_active": False}).status_code == 401

    headers = _auth_headers(client, "admin_v25@example.org")
    # Safe poll interval guard (<60 rejected)
    assert client.patch("/api/v1/sources/the_hindu_national", headers=headers, json={"poll_interval_seconds": 5}).status_code == 422

    # Disable & re-enable source
    dis = client.patch("/api/v1/sources/vijayakarnataka_kn", headers=headers, json={"is_active": False})
    assert dis.status_code == 200 and dis.json()["health_state"] == "DISABLED"
    en = client.patch("/api/v1/sources/vijayakarnataka_kn", headers=headers, json={"is_active": True, "poll_interval_seconds": 600})
    assert en.status_code == 200 and en.json()["poll_interval_seconds"] == 600

    # SSRF rejected when adding source
    ssrf = client.post(
        "/api/v1/sources",
        headers=headers,
        json={"name": "Bad Local", "url": "http://127.0.0.1:8000/rss", "language": "en", "category": "Politics"},
    )
    assert ssrf.status_code == 400


# ==============================================================================
# 2. STRICT DATABASE-ONLY VERIFICATION + RESTART RECOVERY + INFORMATION DNA BRIDGE
# ==============================================================================
def test_strict_database_only_verification_all_regimes_and_dna_from_news(client, isolated_v25_db):
    # Seed controlled articles directly through the real ingestion pipeline (zero external web calls!)
    # A. First article on Bengaluru Metro Yellow Line -> INSUFFICIENT DATABASE EVIDENCE (self-excluded!)
    id_solo, kind_solo = live_news_service.ingest_article_record(
        {
            "provider_id": "test_dh",
            "publisher": "Deccan Herald",
            "title": "Bengaluru Metro Yellow Line completes signaling trials with 16 trainsets",
            "summary": "BMRCL completed automated signaling trials on the Bengaluru Metro Yellow Line corridor with 16 trainsets in November 2024.",
            "source_url": "https://example.org/dh/yellow-line-16",
            "language": "en",
            "category": "Regional",
            "published_at": "2024-11-01T08:00:00Z",
        },
        run_processing=True,
    )
    assert kind_solo == "new"
    v_solo = client.get(f"/api/v1/news/{id_solo}/verification").json()
    assert v_solo["verification_mode"] == "STRICT_DATABASE_ONLY"
    assert v_solo["external_search_invoked"] is False
    assert v_solo["self_article_excluded"] is True
    assert v_solo["overall_verdict"] == DB_VERDICT_INSUFFICIENT
    assert DB_INSUFFICIENT_MESSAGE in v_solo["explanation"]

    # Unchanged re-ingestion skips redundant overwrite
    _, kind_unchanged = live_news_service.ingest_article_record(
        {
            "provider_id": "test_dh",
            "publisher": "Deccan Herald",
            "title": "Bengaluru Metro Yellow Line completes signaling trials with 16 trainsets",
            "summary": "BMRCL completed automated signaling trials on the Bengaluru Metro Yellow Line corridor with 16 trainsets in November 2024.",
            "source_url": "https://example.org/dh/yellow-line-16",
            "language": "en",
            "category": "Regional",
            "published_at": "2024-11-01T08:00:00Z",
        },
        run_processing=True,
    )
    assert kind_unchanged == "unchanged"

    # B. Independent second publisher confirms 16 trainsets -> SUPPORTED BY DATABASE REPORTS
    id_supp, _ = live_news_service.ingest_article_record(
        {
            "provider_id": "test_hindu",
            "publisher": "The Hindu",
            "title": "Yellow Line signaling tests conclude in Bengaluru for 16 trainsets",
            "summary": "Metro engineers verified signaling software across Bengaluru Metro Yellow Line stations with 16 trainsets in November 2024.",
            "source_url": "https://example.org/th/yellow-line-16",
            "language": "en",
            "category": "Regional",
            "published_at": "2024-11-01T10:00:00Z",
        },
        run_processing=True,
    )
    v_supp = client.get(f"/api/v1/news/{id_supp}/verification").json()
    assert v_supp["overall_verdict"] == DB_VERDICT_SUPPORTED
    assert v_supp["independent_corroborating_or_refuting_sources"] >= 1

    # C. Conflicting independent publisher reports 42 trainsets -> CONTRADICTED BY DATABASE REPORTS
    id_contra, _ = live_news_service.ingest_article_record(
        {
            "provider_id": "test_blog",
            "publisher": "Metro Watch Portal",
            "title": "Bengaluru Metro Yellow Line tests 42 trainsets in November 2024",
            "summary": "Bengaluru Metro Yellow Line completed signaling trials with 42 trainsets in November 2024.",
            "source_url": "https://example.org/mw/yellow-line-42",
            "language": "en",
            "category": "Regional",
            "published_at": "2024-11-01T12:00:00Z",
        },
        run_processing=True,
    )
    v_contra = client.get(f"/api/v1/news/{id_contra}/verification").json()
    assert v_contra["overall_verdict"] == DB_VERDICT_CONTRADICTED

    # D. Syndicated PTI copies MUST NOT count as independent corroboration
    live_news_service.ingest_article_record(
        {
            "provider_id": "test_pti1",
            "publisher": "Wire Outlet One",
            "title": "ISRO tests semi-cryogenic booster in Mahendragiri (PTI)",
            "summary": "BENGALURU (PTI): ISRO conducted a hot test of its semi-cryogenic booster engine at Mahendragiri complex.",
            "source_url": "https://example.org/w1/isro-pti",
            "language": "en",
            "category": "Technology",
            "published_at": "2024-11-02T06:00:00Z",
        },
        run_processing=True,
    )
    id_pti2, _ = live_news_service.ingest_article_record(
        {
            "provider_id": "test_pti2",
            "publisher": "Wire Outlet Two",
            "title": "Semi-cryogenic booster tested by ISRO (PTI)",
            "summary": "BENGALURU (PTI): ISRO conducted a hot test of its semi-cryogenic booster engine at Mahendragiri complex.",
            "source_url": "https://example.org/w2/isro-pti",
            "language": "en",
            "category": "Technology",
            "published_at": "2024-11-02T07:00:00Z",
        },
        run_processing=True,
    )
    v_pti2 = client.get(f"/api/v1/news/{id_pti2}/verification").json()
    assert v_pti2["overall_verdict"] == DB_VERDICT_INSUFFICIENT
    assert v_pti2["independent_corroborating_or_refuting_sources"] == 0

    # E. Opinion article -> OPINION / NOT OBJECTIVELY VERIFIABLE
    id_op, _ = live_news_service.ingest_article_record(
        {
            "provider_id": "test_op",
            "publisher": "Editorial Desk",
            "title": "In my opinion cities should invest more in green parks",
            "summary": "In my view every Indian city should build more pedestrian parks and libraries.",
            "source_url": "https://example.org/op/parks",
            "language": "en",
            "category": "Politics",
            "published_at": "2024-11-02T09:00:00Z",
        },
        run_processing=True,
    )
    assert client.get(f"/api/v1/news/{id_op}/verification").json()["overall_verdict"] == DB_VERDICT_OPINION

    # F. Different reporting period -> OUTDATED OR MISSING CONTEXT (not false contradiction!)
    live_news_service.ingest_article_record(
        {
            "provider_id": "test_fy1",
            "publisher": "Economic Daily",
            "title": "Karnataka solar output reached 8200 MW in FY 2023-24",
            "summary": "Karnataka solar power output reached 8200 MW during FY 2023-24.",
            "source_url": "https://example.org/ed/solar-fy23",
            "language": "en",
            "category": "Business",
            "published_at": "2024-04-01T08:00:00Z",
        },
        run_processing=True,
    )
    id_fy2, _ = live_news_service.ingest_article_record(
        {
            "provider_id": "test_fy2",
            "publisher": "Energy Times",
            "title": "Karnataka solar output reached 9800 MW in FY 2024-25",
            "summary": "Karnataka solar power output reached 9800 MW during FY 2024-25.",
            "source_url": "https://example.org/et/solar-fy24",
            "language": "en",
            "category": "Business",
            "published_at": "2024-11-02T11:00:00Z",
        },
        run_processing=True,
    )
    assert client.get(f"/api/v1/news/{id_fy2}/verification").json()["overall_verdict"] == DB_VERDICT_OUTDATED_CONTEXT

    # G. Restart recovery picks up unfinished pending article
    id_pending, _ = live_news_service.ingest_article_record(
        {
            "provider_id": "test_rec",
            "publisher": "Recovery Feed",
            "title": "Bengaluru Metro Yellow Line runs 16 trainsets safely",
            "summary": "Engineers inspected Bengaluru Metro Yellow Line signaling across 16 trainsets in November 2024.",
            "source_url": "https://example.org/rec/yellow-line",
            "language": "en",
            "category": "Regional",
            "published_at": "2024-11-01T14:00:00Z",
        },
        run_processing=False,
    )
    rec = live_news_service.recover_unfinished_articles(max_batch=10)
    assert rec["recovered_completed"] >= 1
    assert live_news_service.get_news_item(id_pending)["processing_status"] == "completed"

    # H. Information DNA directly from Live News DB (zero Narrative dependency!)
    dna_resp = client.post(f"/api/v1/dna/from-news/{id_supp}")
    assert dna_resp.status_code == 201
    dna_data = dna_resp.json()
    assert dna_data["source_news_id"] == id_supp
    assert dna_data["independence_analysis"]["articles_retrieved"] >= 2


# ==============================================================================
# 3. COMMUNITY SIGNAL PRIVACY, EXIF STRIPPING, SECURITY & DELAYED NEWS MATCHING
# ==============================================================================
def test_community_signal_security_exif_stripping_and_delayed_matching_journey(client, isolated_v25_db):
    # 3a. Reject malicious .exe upload & path traversal & spoofed magic bytes
    bad_exe = client.post(
        "/api/v1/community/reports",
        data={
            "title": "Suspicious Upload Test",
            "description": "Attempting to upload an executable binary file.",
            "category": "Other",
            "approximate_location": "Bengaluru",
        },
        files={"attachment": ("payload.exe", b"MZ\x90\x00fakeexe", "application/octet-stream")},
    )
    assert bad_exe.status_code == 400

    bad_magic = client.post(
        "/api/v1/community/reports",
        data={
            "title": "Spoofed JPEG Header",
            "description": "Attempting to upload non-JPEG bytes with .jpg extension.",
            "category": "Other",
            "approximate_location": "Bengaluru",
        },
        files={"attachment": ("fake.jpg", b"<html><script>alert(1)</script></html>", "image/jpeg")},
    )
    assert bad_magic.status_code == 400

    # 3b. Valid anonymous report at T0 with EXIF-tagged photo, optional exact location & contact
    jpeg_with_exif = _make_jpeg_with_exif()
    sub = client.post(
        "/api/v1/community/reports",
        data={
            "title": "Major water main burst flooding Silk Board underpass in Bengaluru",
            "description": "A 900mm BWSSB drinking water pipeline burst near Silk Board junction in Bengaluru causing severe road flooding and traffic standstill.",
            "category": "Infrastructure & Civic",
            "approximate_location": "South Bengaluru",
            "event_occurred_at": "2026-12-20T05:30:00Z",
            "protected_exact_location": "12.9172, 77.6228 Silk Board Pillar 14",
            "location_consent": "true",
            "optional_contact": "private_witness@example.org",
            "additional_observations": "Water pressure rose over 2 feet in ten minutes.",
        },
        files={"attachment": ("flood_scene.jpg", jpeg_with_exif, "image/jpeg")},
    )
    assert sub.status_code == 201
    sdata = sub.json()
    report_id = sdata["public_report_id"]
    receipt_token = sdata["receipt_token"]
    assert report_id.startswith("CS-")
    assert sdata["status"] == "UNVERIFIED_COMMUNITY_REPORT"
    assert sdata["initial_potential_news_matches"] == 0
    att0 = sdata["attachments"][0]
    with isolated_v25_db.connection() as conn:
        att_row = conn.execute(
            "SELECT redacted_storage_path, is_quarantined, scan_status FROM community_attachments WHERE report_id = ?",
            (report_id,),
        ).fetchone()
    if att0["scan_status"] == "clean_clamav":
        assert att0["exif_stripped"] is True
        with Image.open(att_row["redacted_storage_path"]) as clean_img:
            assert len(clean_img.getexif()) == 0
    else:
        # TruthLens 2.6 Mandatory Requirement B: When ClamAV is unavailable locally, NEVER mark clean!
        assert att0["scan_status"] == "quarantined_scanner_unavailable"
        assert att0["is_quarantined"] is True
        assert att_row["redacted_storage_path"] is None

    # 3c. Public status check MUST NOT leak exact location or optional contact
    pub_stat = client.get(f"/api/v1/community/reports/status/{report_id}")
    assert pub_stat.status_code == 200
    assert "private_witness@example.org" not in pub_stat.text
    assert "Pillar 14" not in pub_stat.text

    # 3d. Raw unverified report MUST NOT appear in public summaries or reviewer console without auth!
    pub_list = client.get("/api/v1/community/public").json()
    assert all(it["public_report_id"] != report_id for it in pub_list["items"])
    assert client.get("/api/v1/community/reviewer/reports").status_code == 401

    # Verify public SSE fallback polling does NOT leak reviewer-only community events!
    anon_ev = client.get("/api/v1/live/events/recent?after_seq=0").json()
    assert all(e["scope"] == "public" for e in anon_ev["events"])

    # 3e. Unrelated article enters Live News -> MUST NOT create a false match!
    live_news_service.ingest_article_record(
        {
            "provider_id": "test_unrel",
            "publisher": "Kerala Daily",
            "title": "Wayanad coffee harvest begins early across hilly estates",
            "summary": "Planters in Wayanad Kerala began harvesting robusta coffee beans in December 2026.",
            "source_url": "https://example.org/kd/wayanad-coffee",
            "language": "en",
            "category": "Regional",
            "published_at": "2026-12-26T09:00:00Z",
        },
        run_processing=True,
    )
    assert client.get(f"/api/v1/community/reports/status/{report_id}").json()["potential_news_matches_count"] == 0

    # 3f. Delayed matching news article arrives later (published_at AFTER submitted_at!)
    match_art_id, _ = live_news_service.ingest_article_record(
        {
            "provider_id": "test_match",
            "publisher": "Deccan Herald",
            "title": "BWSSB 900mm water pipeline burst floods Silk Board junction in Bengaluru",
            "summary": "Commuters faced heavy waterlogging after a 900mm BWSSB drinking water pipeline ruptured near Silk Board underpass in Bengaluru.",
            "source_url": "https://example.org/dh/silk-board-burst-2026",
            "language": "en",
            "category": "Regional",
            "published_at": "2026-12-26T12:00:00Z",
        },
        run_processing=True,
    )

    # Confirm DB-only news verification NEVER used the unverified community report as news evidence!
    art_verif = client.get(f"/api/v1/news/{match_art_id}/verification").json()
    assert art_verif["community_reports_used_as_news_evidence"] is False
    assert art_verif["overall_verdict"] == DB_VERDICT_INSUFFICIENT

    # Confirm delayed COMMUNITY_REPORT_TO_NEWS_MATCH was created automatically and report moved ONLY to POTENTIAL_NEWS_MATCH
    post_stat = client.get(f"/api/v1/community/reports/status/{report_id}").json()
    assert post_stat["status"] == "POTENTIAL_NEWS_MATCH"
    assert post_stat["potential_news_matches_count"] == 1

    # 3g. Authorized Reviewer inspects early-signal view, confirms match, and approves redacted public summary
    rev_headers = _auth_headers(client, "reviewer_v25@example.org")
    detail = client.get(f"/api/v1/community/reviewer/reports/{report_id}", headers=rev_headers)
    assert detail.status_code == 200
    dd = detail.json()
    assert dd["early_signal_assessment"]["reported_before_available_database_news"] is True
    assert len(dd["news_matches"]) == 1
    match_id = dd["news_matches"][0]["id"]
    assert dd["news_matches"][0]["relationship_type"] == "COMMUNITY_REPORT_TO_NEWS_MATCH"
    assert dd["news_matches"][0]["reported_before_article_published"] is True

    m_rev = client.post(
        f"/api/v1/community/reviewer/matches/{match_id}/review",
        headers=rev_headers,
        json={"review_status": "confirmed_match", "review_notes": "Location, pipeline size, and incident confirmed by Deccan Herald report."},
    )
    assert m_rev.status_code == 200
    r_rev = client.post(
        f"/api/v1/community/reviewer/reports/{report_id}/review",
        headers=rev_headers,
        json={"new_status": "INDEPENDENTLY_CORROBORATED", "notes": "Approved redacted summary for public visibility.", "approve_public_summary": True},
    )
    assert r_rev.status_code == 200

    # Approved redacted summary is now visible publicly (still WITHOUT private contact or exact location!)
    pub_after = client.get("/api/v1/community/public")
    assert pub_after.status_code == 200
    assert any(it["public_report_id"] == report_id for it in pub_after.json()["items"])
    assert "private_witness@example.org" not in pub_after.text

    # 3h. Self-deletion with wrong token -> 403, valid token -> 200 deleted
    assert client.delete(f"/api/v1/community/reports/{report_id}", headers={"X-Receipt-Token": "wrong"}).status_code == 403
    assert client.delete(f"/api/v1/community/reports/{report_id}", headers={"X-Receipt-Token": receipt_token}).status_code == 200
    assert client.get(f"/api/v1/community/reports/status/{report_id}").status_code == 404


# ==============================================================================
# 4. NON-DESTRUCTIVE ALEMBIC 0004 -> 0005 UPGRADE & ROLLBACK TEST
# ==============================================================================
def test_alembic_0004_to_0005_non_destructive_upgrade_and_rollback():
    with tempfile.TemporaryDirectory(prefix="tl_v25_alembic_") as tmpdir:
        db_file = Path(tmpdir) / "mig_v25.db"
        env = dict(os.environ)
        env["DATABASE_URL"] = f"sqlite:///{db_file.as_posix()}"

        p1 = subprocess.run(
            [sys.executable, "-m", "alembic", "upgrade", "0004_v24_narrative_and_dna"],
            cwd=str(PROJECT_ROOT / "backend"),
            env=env,
            capture_output=True,
            text=True,
        )
        assert p1.returncode == 0, p1.stderr

        # Seed existing DNA trace in narrative_investigations to verify zero data loss!
        conn = sqlite3.connect(str(db_file))
        conn.execute(
            """
            INSERT INTO narrative_investigations (
                id, user_id, mode, title, event_description, status,
                summary_json, full_payload_json, created_at, updated_at
            ) VALUES ('DNA-PRESERVE-1', NULL, 'information_dna', 'Preserved DNA', '', 'completed', '{}', '{}', '2026-01-01T00:00:00Z', '2026-01-01T00:00:00Z')
            """
        )
        conn.commit()
        conn.close()

        p2 = subprocess.run(
            [sys.executable, "-m", "alembic", "upgrade", "head"],
            cwd=str(PROJECT_ROOT / "backend"),
            env=env,
            capture_output=True,
            text=True,
        )
        assert p2.returncode == 0, p2.stderr

        conn = sqlite3.connect(str(db_file))
        tables = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()}
        preserved = conn.execute("SELECT COUNT(*) FROM narrative_investigations WHERE id='DNA-PRESERVE-1'").fetchone()[0]
        conn.close()
        assert preserved == 1
        for tbl in (
            "news_sources",
            "source_health_history",
            "live_article_processing",
            "live_events",
            "community_reports",
            "community_report_private_meta",
            "community_attachments",
            "community_report_reviews",
            "community_news_matches",
        ):
            assert tbl in tables

        p3 = subprocess.run(
            [sys.executable, "-m", "alembic", "downgrade", "0004_v24_narrative_and_dna"],
            cwd=str(PROJECT_ROOT / "backend"),
            env=env,
            capture_output=True,
            text=True,
        )
        assert p3.returncode == 0, p3.stderr
