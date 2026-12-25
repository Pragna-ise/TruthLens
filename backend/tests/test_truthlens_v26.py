"""
TruthLens 2.6 Reliability, Adversarial Verification, ClamAV Quarantine,
Source Diversity, Bilingual Benchmark & Alembic 0006 Test Suite
"""

from __future__ import annotations

import io
import os
import subprocess
import sys
import tempfile
from pathlib import Path

from fastapi.testclient import TestClient
from PIL import Image

os.environ["ENABLE_ML_MODELS"] = "false"
os.environ["ENABLE_WIKIPEDIA_EVIDENCE"] = "false"
os.environ["ENABLE_BACKGROUND_INGESTION"] = "false"

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from backend.app.db.database import TruthLensDatabase
from backend.app.main import app
from backend.app.services.community_signal_service import CommunitySignalService
from backend.app.services.db_only_verification_service import (
    DB_INSUFFICIENT_MESSAGE,
    DB_VERDICT_INSUFFICIENT,
    DB_VERDICT_MIXED,
    DB_VERDICT_OUTDATED_CONTEXT,
    DB_VERDICT_SUPPORTED,
    DatabaseOnlyVerificationService,
)
from backend.app.services.live_news_service import LiveNewsService
from backend.app.services.malware_scanner_service import EICAR_SIGNATURE, MalwareScannerService
from backend.app.services.source_diversity_service import SourceDiversityService


def _png_bytes() -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", (24, 24), color=(15, 95, 185)).save(buf, format="PNG")
    return buf.getvalue()


def test_v26_structured_claims_discrepancy_taxonomy_and_traceability(tmp_path):
    tdb = TruthLensDatabase(f"sqlite:///{(tmp_path / 'v26_verif.db').as_posix()}")
    lns = LiveNewsService(database=tdb)

    # 1. Seed initial report + later updated revision (must classify updated_report -> OUTDATED OR MISSING CONTEXT, NOT false CONTRADICTED)
    lns.ingest_article_record(
        {
            "id": "T26-INIT",
            "publisher": "Regional Desk",
            "title": "Wayanad landslide toll stands at 110 deaths on day one",
            "summary": "Initial survey reported 110 deaths in Wayanad after heavy rainfall.",
            "source_url": "https://regional-desk.example/wayanad-110",
            "published_at": "2026-12-10T08:00:00+00:00",
            "language": "en",
        },
        run_processing=False,
    )
    lns.ingest_article_record(
        {
            "id": "T26-UPDATED",
            "publisher": "National Desk",
            "title": "Wayanad landslide toll revised upward to 231 deaths",
            "summary": "Rescue officials in Wayanad revised and updated the toll to 231 deaths after five days.",
            "source_url": "https://national-desk.example/wayanad-231",
            "published_at": "2026-12-14T15:00:00+00:00",
            "language": "en",
        },
        run_processing=False,
    )

    svc = DatabaseOnlyVerificationService(database=tdb)
    res = svc.verify_article_from_database("T26-INIT")
    assert res is not None
    assert res["external_search_invoked"] is False
    assert res["overall_verdict"] == DB_VERDICT_OUTDATED_CONTEXT
    assert res["discrepancy_summary"].get("updated_report", 0) >= 1
    assert len(res["claims"]) >= 1
    c0 = res["claims"][0]
    assert "subject" in c0 and "object" in c0 and "named_entities" in c0
    ctx = res["context_database_reports"]
    assert len(ctx) >= 1
    assert ctx[0]["relevant_excerpt"]
    assert ctx[0]["matched_claim"]
    assert ctx[0]["source_url"] == "https://national-desk.example/wayanad-231"

    # 2. Repeated syndicated wire copies must NOT produce SUPPORTED (0 independent reporting paths!)
    lns.ingest_article_record(
        {
            "id": "T26-WIRE-1",
            "publisher": "Daily Wire A",
            "title": "PTI: ISRO opens deep space relay station in Hassan district",
            "summary": "According to PTI report, ISRO inaugurated a new deep space relay station in Hassan district.",
            "source_url": "https://wire-a.example/isro-hassan",
            "published_at": "2026-12-20T09:00:00+00:00",
            "language": "en",
        },
        run_processing=False,
    )
    lns.ingest_article_record(
        {
            "id": "T26-WIRE-2",
            "publisher": "Daily Wire B",
            "title": "ISRO opens deep space relay station in Hassan district (PTI)",
            "summary": "Per PTI dispatch, ISRO inaugurated a new deep space relay station in Hassan district.",
            "source_url": "https://wire-b.example/isro-hassan",
            "published_at": "2026-12-20T09:30:00+00:00",
            "language": "en",
        },
        run_processing=False,
    )
    w_res = svc.verify_article_from_database("T26-WIRE-1")
    assert w_res is not None
    assert w_res["overall_verdict"] == DB_VERDICT_INSUFFICIENT
    assert w_res["independent_reporting_paths_count"] == 0
    assert DB_INSUFFICIENT_MESSAGE in w_res["explanation"]

    # 3. Live-UAT regression guard: Fact-check debunking unrelated viral visuals around an event
    #    MUST NOT falsely mark a mainstream news explainer about the underlying event as CONTRADICTED!
    lns.ingest_article_record(
        {
            "id": "T26-EVENT-EXPLAINER",
            "publisher": "The Hindu",
            "title": "An Assembly siege: What triggered the protest by tribal groups in Chhattisgarh",
            "summary": "Tribal groups staged a protest near the Chhattisgarh Assembly over forest rights policies.",
            "source_url": "https://thehindu.example/chhattisgarh-explainer",
            "published_at": "2026-12-25T10:00:00+00:00",
            "language": "en",
        },
        run_processing=False,
    )
    lns.ingest_article_record(
        {
            "id": "T26-VISUAL-DEBUNK",
            "publisher": "Alt News",
            "title": "Visuals from South African festival falsely viral as Chhattisgarh assembly disruption",
            "summary": "An unrelated video from a South African festival is falsely viral as Chhattisgarh assembly protest disruption.",
            "source_url": "https://altnews.example/chhattisgarh-viral-visuals",
            "published_at": "2026-12-25T11:00:00+00:00",
            "language": "en",
            "source_category": "independent_fact_check",
        },
        run_processing=False,
    )
    v_expl = svc.verify_article_from_database("T26-EVENT-EXPLAINER")
    assert v_expl is not None
    assert v_expl["overall_verdict"] != "CONTRADICTED BY DATABASE REPORTS"
    assert len(v_expl["contradicting_database_reports"]) == 0


def test_v26_clamav_quarantine_eicar_and_duplicate_community_reports(tmp_path):
    tdb = TruthLensDatabase(f"sqlite:///{(tmp_path / 'v26_comm.db').as_posix()}")
    cs = CommunitySignalService(database=tdb)
    cs._quarantine_dir = tmp_path / "quarantine"
    cs._restricted_dir = tmp_path / "restricted"
    cs._redacted_dir = tmp_path / "redacted"
    for d in (cs._quarantine_dir, cs._restricted_dir, cs._redacted_dir):
        d.mkdir(parents=True, exist_ok=True)

    # 1. EICAR test signature must be rejected and immediately purged from quarantine
    try:
        cs.submit_report(
            title="EICAR attachment test",
            description="Uploading EICAR signature inside a PDF header to confirm immediate rejection.",
            approximate_location="Bengaluru",
            attachments=[("eicar.pdf", b"%PDF-1.4\n" + EICAR_SIGNATURE)],
        )
        assert False, "Expected EICAR upload to be rejected"
    except ValueError as exc:
        assert "malware" in str(exc).lower() or "eicar" in str(exc).lower()
    assert list(cs._quarantine_dir.glob("*")) == []

    # 2. Unavailable ClamAV scanner -> MUST stay quarantined (`quarantined_scanner_unavailable`, NEVER marked clean!)
    class _UnavailableScanner:
        def scan_quarantined_file(self, quarantine_path: Path, content_bytes: bytes):
            return {
                "scan_status": "quarantined_scanner_unavailable",
                "infected": False,
                "quarantined": True,
                "scanner_engine": "clamav_unavailable",
                "signature": None,
                "scanned_at": "2026-12-25T10:00:00+00:00",
                "scanner_error": "clamd not reachable",
            }

    r_unavail = cs.submit_report(
        title="Road cave-in near Indiranagar Metro pillar",
        description="Observed a two-meter pavement collapse near Indiranagar Metro entrance in Bengaluru.",
        approximate_location="Indiranagar, Bengaluru",
        attachments=[("cavein.png", _png_bytes())],
        scanner=_UnavailableScanner(),
    )
    att = r_unavail["attachments"][0]
    assert att["is_quarantined"] is True
    assert att["scan_status"] == "quarantined_scanner_unavailable"
    assert att["public_preview_blocked"] is True
    assert att["exif_stripped"] is False

    # 3. Duplicate submission detection links duplicate cleanly
    r_dup = cs.submit_report(
        title="Road cave-in near Indiranagar Metro pillar",
        description="Observed a two-meter pavement collapse near Indiranagar Metro entrance in Bengaluru.",
        approximate_location="Indiranagar, Bengaluru",
    )
    assert r_dup["duplicate_detected"] is True
    assert r_dup["duplicate_of_report_id"] == r_unavail["public_report_id"]
    assert "duplicate_exact_submission" in r_dup["spam_flags"]

    # 4. Simulated clean ClamAV releases from quarantine & strips EXIF
    class _CleanScanner:
        def scan_quarantined_file(self, quarantine_path: Path, content_bytes: bytes):
            return {
                "scan_status": "clean_clamav",
                "infected": False,
                "quarantined": False,
                "scanner_engine": "clamd_mock",
                "signature": None,
                "scanned_at": "2026-12-25T10:01:00+00:00",
                "scanner_error": None,
            }

    r_clean = cs.submit_report(
        title="Waterlogging reported near Silk Board junction",
        description="Heavy rain caused knee-deep waterlogging blocking service lane near Silk Board in Bengaluru.",
        approximate_location="Silk Board, Bengaluru",
        attachments=[("flood.png", _png_bytes())],
        scanner=_CleanScanner(),
    )
    att_c = r_clean["attachments"][0]
    assert att_c["is_quarantined"] is False
    assert att_c["scan_status"] == "clean_clamav"
    assert att_c["exif_stripped"] is True


def test_v26_source_diversity_deduplicates_parent_orgs_and_aggregators(tmp_path):
    tdb = TruthLensDatabase(f"sqlite:///{(tmp_path / 'v26_div.db').as_posix()}")
    lns = LiveNewsService(database=tdb)
    # Seed 3 articles from 3 feeds of The Hindu Group + 1 Google News Kannada aggregator + 1 Alt News
    for idx, (pub, url, lang) in enumerate(
        [
            ("The Hindu", "https://thehindu.example/a1", "en"),
            ("The Hindu Business", "https://thehindu.example/a2", "en"),
            ("The Hindu Technology", "https://thehindu.example/a3", "en"),
            ("Google News Kannada", "https://news.google.example/kn1", "kn"),
            ("Alt News", "https://altnews.example/fc1", "en"),
        ],
        start=1,
    ):
        lns.ingest_article_record(
            {
                "id": f"DIV-{idx}",
                "publisher": pub,
                "title": f"Sample verified headline {idx} from {pub}",
                "summary": f"Detailed body summary number {idx} from {pub} regarding public policy.",
                "source_url": url,
                "published_at": "2026-12-25T08:00:00+00:00",
                "language": lang,
            },
            run_processing=False,
        )

    div = SourceDiversityService(database=tdb).evaluate_diversity()
    fs = div["feed_summary"]
    adm = div["article_diversity_metrics"]
    assert fs["configured_feeds"] >= 19
    assert fs["unique_parent_organizations_configured"] >= 15
    assert fs["unique_parent_organizations_configured"] < fs["configured_feeds"]
    assert "The Hindu Group" in fs["multi_feed_parent_organizations"]
    assert len(fs["multi_feed_parent_organizations"]["The Hindu Group"]) == 3
    assert "Google News Kannada" in fs["aggregator_feeds"]
    assert adm["publisher_concentration"]["top_parent_organization"] == "The Hindu Group"
    assert adm["publisher_concentration"]["top_parent_org_share_pct"] == 60.0
    assert any("ONE parent publishing organization" in x for x in div["diversity_limitations"])


def test_v26_api_endpoints_and_save_investigation_history():
    client = TestClient(app)
    r_div = client.get("/api/v1/sources/diversity")
    assert r_div.status_code == 200
    d_body = r_div.json()
    assert "feed_summary" in d_body and "article_diversity_metrics" in d_body and "diversity_limitations" in d_body

    r_info = client.get("/api/v1/community/info")
    assert r_info.status_code == 200
    assert "malware_scanner" in r_info.json()
    assert r_info.json()["malware_scanner"]["eicar_prescreen_active"] is True

    r_sys = client.get("/api/v1/system/status")
    assert r_sys.status_code == 200
    assert "malware_scanner" in r_sys.json()
    assert "source_diversity_summary" in r_sys.json()

    # Save a live news article's DB verification to Investigation History cleanly
    r_news = client.get("/api/v1/news?page_size=2")
    assert r_news.status_code == 200
    items = r_news.json().get("items", [])
    if items:
        nid = items[0]["id"]
        r_save = client.post(f"/api/v1/news/{nid}/save-investigation")
        assert r_save.status_code == 200
        sbody = r_save.json()
        assert sbody["saved"] is True
        assert sbody["investigation_id"]


def test_v26_bilingual_benchmark_honesty_and_kappa():
    from experiments.evaluate_truthlens_26_bilingual_benchmark import (
        audit_500_human_benchmark,
        compute_cohens_kappa,
    )

    assert compute_cohens_kappa(["A", "B", "A", "B"], ["A", "B", "A", "B"]) == 1.0
    assert compute_cohens_kappa(["A", "B", "A", "B"], ["A", "B", "B", "B"]) == 0.5
    audit = audit_500_human_benchmark()
    assert audit["schema_valid"] is True
    assert audit["benchmark_status"] == "PENDING_EXTERNAL_VALIDATION"
    assert audit["current_human_annotated_examples"] == 0
    assert audit["remaining_gap"] == 500


def test_v26_alembic_0006_upgrade_and_rollback_non_destructive(tmp_path):
    db_file = tmp_path / "alembic_v26_test.db"
    env = dict(os.environ)
    env["DATABASE_URL"] = f"sqlite:///{db_file.as_posix()}"
    backend_dir = PROJECT_ROOT / "backend"

    up = subprocess.run([sys.executable, "-m", "alembic", "upgrade", "head"], cwd=str(backend_dir), env=env, capture_output=True, text=True)
    assert up.returncode == 0, f"alembic upgrade head failed: {up.stderr}"

    # Verify new columns exist on community_attachments & community_reports
    import sqlite3
    conn = sqlite3.connect(str(db_file))
    att_cols = {r[1] for r in conn.execute("PRAGMA table_info(community_attachments)").fetchall()}
    rep_cols = {r[1] for r in conn.execute("PRAGMA table_info(community_reports)").fetchall()}
    conn.close()
    assert {"quarantine_storage_path", "is_quarantined", "scanner_engine", "scanned_at", "scanner_error"}.issubset(att_cols)
    assert {"content_fingerprint", "duplicate_of_report_id", "spam_flags_json"}.issubset(rep_cols)

    # Verify clean downgrade 0006 -> 0005 and re-upgrade 0005 -> 0006
    down = subprocess.run([sys.executable, "-m", "alembic", "downgrade", "0005_v25_live_news_and_community_signal"], cwd=str(backend_dir), env=env, capture_output=True, text=True)
    assert down.returncode == 0, f"alembic downgrade 0006->0005 failed: {down.stderr}"

    reup = subprocess.run([sys.executable, "-m", "alembic", "upgrade", "head"], cwd=str(backend_dir), env=env, capture_output=True, text=True)
    assert reup.returncode == 0, f"alembic re-upgrade head failed: {reup.stderr}"
