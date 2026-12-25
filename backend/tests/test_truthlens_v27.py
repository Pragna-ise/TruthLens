"""
TruthLens 2.7 Final Gap-Closure, Unified Evidence Explorer, Operational Recovery,
Structured Secret-Redacting Logging & PostgreSQL DDL Compatibility Test Suite
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

from fastapi.testclient import TestClient

os.environ["ENABLE_ML_MODELS"] = "false"
os.environ["ENABLE_WIKIPEDIA_EVIDENCE"] = "false"
os.environ["ENABLE_BACKGROUND_INGESTION"] = "false"

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from backend.app.core.logging_config import redact_secrets
from backend.app.db.database import TruthLensDatabase
from backend.app.main import app
from backend.app.services.community_signal_service import CommunitySignalService
from backend.app.services.evidence_explorer_service import EvidenceExplorerService
from backend.app.services.live_news_service import LiveNewsService
from scripts.verify_optional_models import verify_postgresql_alembic_ddl_compilation


def test_v27_unified_evidence_explorer_stream_separation_and_privacy(tmp_path):
    tdb = TruthLensDatabase(f"sqlite:///{(tmp_path / 'v27_ev.db').as_posix()}")
    lns = LiveNewsService(database=tdb)
    cs = CommunitySignalService(database=tdb)
    cs._quarantine_dir = tmp_path / "q"
    cs._restricted_dir = tmp_path / "r"
    cs._redacted_dir = tmp_path / "p"
    for d in (cs._quarantine_dir, cs._restricted_dir, cs._redacted_dir):
        d.mkdir(parents=True, exist_ok=True)

    # Seed two independent articles on the same event -> creates real Published News Evidence
    id1, _ = lns.ingest_article_record(
        {
            "id": "EV27-A1",
            "publisher": "The Hindu",
            "title": "BWSSB 900mm drinking water pipeline bursts near Hebbal in Bengaluru",
            "summary": "BWSSB confirmed a 900mm Cauvery drinking water pipeline ruptured near Hebbal flyover in Bengaluru.",
            "source_url": "https://thehindu.example/ev27-hebbal",
            "published_at": "2026-12-24T08:00:00+00:00",
            "language": "en",
        },
        run_processing=False,
    )
    id2, _ = lns.ingest_article_record(
        {
            "id": "EV27-A2",
            "publisher": "Deccan Herald",
            "title": "Hebbal flyover flooded after BWSSB 900mm drinking water pipe rupture in Bengaluru",
            "summary": "Municipal engineers shut valves after the 900mm BWSSB drinking water pipeline broke near Hebbal in Bengaluru.",
            "source_url": "https://deccanherald.example/ev27-hebbal",
            "published_at": "2026-12-24T10:00:00+00:00",
            "language": "en",
        },
        run_processing=True,
    )

    # Submit an anonymous community report with private contact -> must remain STRICTLY separated & redact private data!
    cs.submit_report(
        title="Major BWSSB water pipe burst near Hebbal flyover",
        description="Observed flooding from the 900mm BWSSB drinking water pipeline burst near Hebbal flyover in Bengaluru.",
        approximate_location="Hebbal, Bengaluru",
        event_occurred_at="2026-12-24T07:00:00+00:00",
        optional_contact="top-secret-witness@example.org",
        protected_exact_location="Pillar 22 Exact Coords",
        location_consent=True,
    )

    ev_svc = EvidenceExplorerService(database=tdb)
    pub_res = ev_svc.query_evidence(stream="published_news")
    assert pub_res["total"] >= 1
    first = pub_res["items"][0]
    assert first["stream"] == "published_news"
    assert first["is_verified_news_evidence"] is True
    assert first["relevant_excerpt"]
    assert first["source_url"]

    # Community leads stream MUST be separated, marked is_verified_news_evidence=False, and leak ZERO private metadata!
    lead_res = ev_svc.query_evidence(stream="community_leads")
    assert lead_res["total"] >= 1
    lead = lead_res["items"][0]
    assert lead["stream"] == "community_leads"
    assert lead["is_verified_news_evidence"] is False
    dump = str(lead)
    assert "top-secret-witness@example.org" not in dump
    assert "Pillar 22 Exact Coords" not in dump

    # Unified 3-stream article context connects article + evidence + separated community leads
    ctx = ev_svc.get_article_unified_context(id2)
    assert ctx is not None
    assert ctx["article"]["id"] == id2
    assert ctx["community_leads_separated"]["is_verified_news_evidence"] is False
    assert ctx["community_leads_separated"]["count"] >= 1


def test_v27_api_evidence_explorer_and_operations_endpoints():
    client = TestClient(app)

    r_exp = client.get("/api/v1/evidence/explorer?page_size=10")
    assert r_exp.status_code == 200
    eb = r_exp.json()
    assert "items" in eb and "stream_counts" in eb and "integrity_rules" in eb

    if eb["items"]:
        eid = eb["items"][0]["evidence_id"]
        r_det = client.get(f"/api/v1/evidence/explorer/{eid}")
        assert r_det.status_code == 200
        assert r_det.json()["evidence_id"] == eid

    r_ops = client.get("/api/v1/system/operations")
    assert r_ops.status_code == 200
    ob = r_ops.json()
    assert "dead_letter_queue" in ob
    assert "gap_closure_readiness" in ob
    assert ob["gap_closure_readiness"]["bilingual_500_benchmark"]["target_count"] == 500

    r_retry = client.post("/api/v1/system/retry-dead-letter")
    assert r_retry.status_code == 200
    assert "reset_failed_articles" in r_retry.json()


def test_v27_structured_logging_secret_redaction():
    raw = "Auth failed for Bearer eyJhbGciOiJIUzI1NiJ9.abc.def password=SuperSecret123 receipt_token=tok_xyz99"
    redacted = redact_secrets(raw)
    assert "eyJhbGciOiJIUzI1NiJ9" not in redacted
    assert "SuperSecret123" not in redacted
    assert "tok_xyz99" not in redacted
    assert "[REDACTED]" in redacted


def test_v27_postgresql_alembic_ddl_compiles_cleanly():
    res = verify_postgresql_alembic_ddl_compilation()
    assert res["postgresql_ddl_compilation_ok"] is True
    assert res["tables_generated_in_ddl"] >= 29
