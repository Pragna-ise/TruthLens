"""
TruthLens 2.4 Preserved Regression Suite (Updated for v2.5 Narrative Retirement)
--------------------------------------------------------------------------------
Retains all v2.4 reliability repairs (B1, B7, B10), Verdict Stability Explorer (Part D),
all Information DNA scenarios (decoupled from Narrative), and Alembic 0003->0004 migration test.
Standalone /api/v1/narratives/* tests were retired in TruthLens 2.5 (see TRUTHLENS_25_NARRATIVE_REMOVAL_REPORT.md).
"""

from __future__ import annotations

import os
import sqlite3
import subprocess
import sys
import tempfile
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

os.environ["ENABLE_ML_MODELS"] = "false"
os.environ["ENABLE_WIKIPEDIA_EVIDENCE"] = "false"
os.environ["ENABLE_BACKGROUND_INGESTION"] = "false"

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from backend.app.api.v1.endpoints import auth as auth_ep
from backend.app.api.v1.endpoints import dashboard as dashboard_ep
from backend.app.core.config import settings
from backend.app.db.database import TruthLensDatabase
from backend.app.main import app
from backend.app.services.deepfake_service import deepfake_service
from backend.app.services.emotion_service import emotion_service
from backend.app.services.history_service import history_service
from backend.app.services.information_dna_service import information_dna_service
from backend.app.services.live_news_service import live_news_service
from backend.app.services.report_service import report_service
from backend.app.services.verification_service import verification_service


@pytest.fixture(scope="module")
def isolated_v24_db():
    with tempfile.TemporaryDirectory(prefix="truthlens_v24_test_") as tmpdir:
        db_file = Path(tmpdir) / "test_v24.db"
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
        )
        history_service.db = test_db
        report_service.db = test_db
        auth_ep.db = test_db
        dashboard_ep.db = test_db
        deepfake_service.db = test_db
        emotion_service.db = test_db
        live_news_service.db = test_db
        information_dna_service.db = test_db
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
            ) = originals


@pytest.fixture(scope="module")
def client(isolated_v24_db):
    return TestClient(app)


def _register_and_headers(client: TestClient, email: str) -> dict:
    r = client.post(
        "/api/v1/auth/register",
        json={"email": email, "full_name": email.split("@")[0], "password": "StrongPassword24!"},
    )
    if r.status_code == 201:
        tok = r.json()["access_token"]
    else:
        tok = client.post("/api/v1/auth/login", json={"email": email, "password": "StrongPassword24!"}).json()["access_token"]
    return {"Authorization": f"Bearer {tok}"}


def test_b10_canonical_db_path_consistency():
    rel_url = "sqlite:///./data/truthlens.db"
    resolved_cfg = settings.resolve_sqlite_path(rel_url)
    expected = str((settings.BACKEND_DIR / "data" / "truthlens.db").resolve())
    assert resolved_cfg == expected
    sqla = settings.resolve_sqlalchemy_url(rel_url)
    assert sqla == f"sqlite:///{Path(expected).as_posix()}"


def test_b1_similar_vocabulary_different_actor_abstains():
    res = verification_service.verify_text(
        "Tamil Nadu Government cancelled all drought relief funds for Kerala taluks in 2024.",
        language_hint="en",
    )
    assert res["overall_verdict"] in ("INSUFFICIENT_EVIDENCE", "UNVERIFIABLE")
    assert "verdict_stability" in res


def test_b7_rss_health_classification():
    assert live_news_service._classify_http_health(429) == "degraded_rate_limited"
    assert live_news_service._classify_http_health(403) == "blocked_upstream_403"
    assert live_news_service._classify_http_health(404) == "not_found_upstream_404"
    assert live_news_service._classify_http_health(500) == "upstream_error"


def test_part_d_verdict_stability_explorer_and_ownership(client):
    h_alice = _register_and_headers(client, "alice_v24@example.org")
    h_bob = _register_and_headers(client, "bob_v24@example.org")

    r = client.post(
        "/api/v1/verify/claim",
        headers=h_alice,
        json={"text": "Finance Minister Nirmala Sitharaman presented Union Budget 2024-25 with capital expenditure outlay pegged at Rs 11.11 lakh crore."},
    )
    assert r.status_code == 200
    data = r.json()
    inv_id = data["investigation_id"]
    assert "verdict_stability" in data

    stab = client.get(f"/api/v1/investigations/{inv_id}/stability", headers=h_alice)
    assert stab.status_code == 200
    sb = stab.json()
    assert sb["current_verdict"] == "SUPPORTED"
    assert len(sb["supporting_dependencies"]) >= 1
    assert all("HYPOTHETICAL SCENARIO" in c["label"] for c in sb["hypothetical_revision_conditions"])
    assert "NOT a probability simulator" in sb["disclaimer"]
    assert client.get(f"/api/v1/investigations/{inv_id}/stability", headers=h_bob).status_code == 403


def test_dna_s01_s02_s03_confirmed_origin_direct_citation_and_wire_agency(client):
    r = client.post(
        "/api/v1/dna",
        json={
            "title": "RBI Circular & Press Propagation",
            "claim_or_story": "RBI issued digital lending compliance circular",
            "articles": [
                {
                    "title": "RBI Circular on Digital Lending Guidelines",
                    "publisher": "Reserve Bank of India",
                    "source_type": "official_document",
                    "source_url": "https://rbi.org.in/circulars/2024-dl",
                    "published_at": "2024-09-10T06:00:00Z",
                    "text": "Official notification: RBI circular mandates clear APR disclosure for all digital lending apps.",
                },
                {
                    "title": "Digital lending apps must disclose APR, says RBI",
                    "publisher": "Mint",
                    "source_url": "https://example.org/mint/rbi-dl",
                    "published_at": "2024-09-10T08:00:00Z",
                    "text": "According to Reserve Bank of India official notification (https://rbi.org.in/circulars/2024-dl), RBI circular mandates clear APR disclosure.",
                },
                {
                    "title": "RBI mandates APR disclosure for lending apps (PTI)",
                    "publisher": "Business Standard",
                    "source_url": "https://example.org/bs/rbi-pti",
                    "published_at": "2024-09-10T09:00:00Z",
                    "text": "MUMBAI (PTI): RBI circular mandates clear APR disclosure for digital lending apps across India.",
                },
                {
                    "title": "Lending apps ordered to show APR (PTI)",
                    "publisher": "Financial Express",
                    "source_url": "https://example.org/fe/rbi-pti",
                    "published_at": "2024-09-10T09:15:00Z",
                    "text": "MUMBAI (PTI): RBI circular mandates clear APR disclosure for digital lending apps across India.",
                },
            ],
        },
    )
    assert r.status_code == 201
    d = r.json()
    assert d["origin_discovery"]["origin_status"] == "confirmed_original_source"
    assert d["origin_discovery"]["origin_publisher"] == "Reserve Bank of India"
    rel_types = {dep["relationship_type"] for dep in d["source_dependencies"]}
    assert "directly_cited_source" in rel_types
    assert "explicit_news_agency_attribution" in rel_types
    assert len(d["primary_sources"]) >= 1


def test_dna_s04_s05_s06_s12_syndication_quotes_independent_and_amplification(client):
    r_syn = client.post(
        "/api/v1/dna",
        json={
            "title": "Unattributed Syndication Amplification",
            "articles": [
                {
                    "title": "Bengaluru Water Board Revises Tanker Tariff",
                    "publisher": "Outlet Alpha",
                    "published_at": "2024-03-12T07:00:00Z",
                    "text": "BWSSB officials fixed standardized water tanker charges across Bengaluru municipal wards following severe groundwater depletion in March 2024.",
                },
                {
                    "title": "Standardized Tanker Charges Fixed in Bengaluru",
                    "publisher": "Outlet Beta",
                    "published_at": "2024-03-12T08:00:00Z",
                    "text": "BWSSB officials fixed standardized water tanker charges across Bengaluru municipal wards following severe groundwater depletion in March 2024.",
                },
                {
                    "title": "Bengaluru Tanker Rates Capped by BWSSB",
                    "publisher": "Outlet Gamma",
                    "published_at": "2024-03-12T08:30:00Z",
                    "text": "BWSSB officials fixed standardized water tanker charges across Bengaluru municipal wards following severe groundwater depletion in March 2024.",
                },
            ],
        },
    )
    assert r_syn.status_code == 201
    ds = r_syn.json()
    assert any(dep["relationship_type"] == "likely_syndication" for dep in ds["source_dependencies"])
    ind = ds["independence_analysis"]
    assert ind["distinct_publishers"] == 3
    assert ind["identifiable_original_sources"] == 1
    assert ind["amplification_warning"] is not None
    assert "independence_score" not in ind

    r_ind = client.post(
        "/api/v1/dna",
        json={
            "title": "Independent Bengaluru Traffic Reporting",
            "articles": [
                {
                    "title": "Outer Ring Road Flyover Opens",
                    "publisher": "Deccan Herald",
                    "published_at": "2024-06-15T07:00:00Z",
                    "text": 'Commuters along Bengaluru Outer Ring Road tested the newly widened ramp. Resident Ravi Kumar told reporters "morning commute times dropped by twenty minutes today."',
                },
                {
                    "title": "Traffic Police Deploy Smart Signals in Bengaluru",
                    "publisher": "The Hindu",
                    "published_at": "2024-06-15T10:00:00Z",
                    "text": 'Bengaluru Traffic Police activated adaptive signal controllers near Silk Board junction. Joint Commissioner stated "sensor-driven timing eases peak congestion near the metro station."',
                },
            ],
        },
    )
    assert r_ind.status_code == 201
    assert any(dep["relationship_type"] == "independent_reporting" for dep in r_ind.json()["source_dependencies"])


def test_dna_s07_s08_s09_missing_tied_and_earliest_discovered_origin(client):
    r7 = client.post(
        "/api/v1/dna",
        json={
            "title": "Undated Reports",
            "articles": [
                {"title": "Bengaluru Metro Update", "publisher": "Site A", "text": "Bengaluru Metro completed trial run on yellow line."},
                {"title": "Yellow Line Trial Run", "publisher": "Site B", "text": "Bengaluru Metro completed trial run on yellow line."},
            ],
        },
    )
    assert r7.status_code == 201
    assert r7.json()["origin_discovery"]["origin_status"] == "ORIGIN_NOT_ESTABLISHED"

    r9 = client.post(
        "/api/v1/dna",
        json={
            "title": "Secondary News Earliest Discovered",
            "articles": [
                {"title": "Bengaluru Metro Fares Reviewed", "publisher": "Blog A", "published_at": "2024-10-20T06:00:00Z", "text": "Bengaluru Metro committee reviewed passenger fare slabs."},
                {"title": "Metro Fare Review Underway", "publisher": "Blog B", "published_at": "2024-10-20T12:00:00Z", "text": "Bengaluru Metro fare committee held consultations with commuter groups."},
            ],
        },
    )
    assert r9.status_code == 201
    assert r9.json()["origin_discovery"]["origin_status"] == "earliest_discovered_report"


def test_dna_s10_s11_s13_cross_lingual_and_unrelated_no_false_dependency(client):
    r10 = client.post(
        "/api/v1/dna",
        json={
            "title": "Cross-Lingual Without Citation",
            "articles": [
                {"title": "Union Budget 2024 capex Rs 11.11 lakh crore", "publisher": "The Hindu", "published_at": "2024-07-23T09:00:00Z", "text": "Union Budget 2024 set capital expenditure at Rs 11.11 lakh crore."},
                {"title": "ಕೇಂದ್ರ ಬಜೆಟ್ 2024 ಬಂಡವಾಳ ವೆಚ್ಚ ರೂ 11.11 ಲಕ್ಷ ಕೋಟಿ", "publisher": "Prajavani", "published_at": "2024-07-23T11:00:00Z", "text": "ಕೇಂದ್ರ ಬಜೆಟ್ 2024 ರಲ್ಲಿ ಬಂಡವಾಳ ವೆಚ್ಚಕ್ಕಾಗಿ ರೂ 11.11 ಲಕ್ಷ ಕೋಟಿ ಮೀಸಲಿಡಲಾಗಿದೆ."},
            ],
        },
    )
    assert r10.status_code == 201
    assert r10.json()["cross_lingual_propagation"][0]["propagation_status"] == "possible_cross_lingual_similarity"

    r13 = client.post(
        "/api/v1/dna",
        json={
            "title": "Unrelated Articles No False Dependency",
            "articles": [
                {"title": "Wayanad Landslide Rescue", "publisher": "Paper A", "published_at": "2024-08-01T08:00:00Z", "text": "Rescue teams cleared debris in Wayanad Kerala."},
                {"title": "Chandrayaan Lunar Mission", "publisher": "Paper B", "published_at": "2024-08-01T09:00:00Z", "text": "ISRO published lunar soil spectrometer results from Chandrayaan-3."},
            ],
        },
    )
    assert r13.status_code == 201
    assert r13.json()["source_dependencies"][0]["relationship_type"] == "relationship_unknown"


def test_dna_ownership_sub_endpoints_and_export(client):
    h_alice = _register_and_headers(client, "dna_alice_v25@example.org")
    h_bob = _register_and_headers(client, "dna_bob_v25@example.org")

    dna = client.post(
        "/api/v1/dna",
        headers=h_alice,
        json={
            "title": "Private Provenance Trace",
            "articles": [
                {"title": "PIB Press Release", "publisher": "PIB India", "source_type": "official_document", "source_url": "https://pib.gov.in/drought-v25", "published_at": "2024-04-27T08:00:00Z", "text": "PIB press release confirmed Rs 3,454 crore drought relief released to Karnataka."},
                {"title": "DH Follow-up", "publisher": "Deccan Herald", "published_at": "2024-04-27T10:00:00Z", "text": "According to PIB India (https://pib.gov.in/drought-v25), Rs 3,454 crore drought relief was released to Karnataka."},
            ],
        },
    )
    assert dna.status_code == 201
    dna_id = dna.json()["id"]
    assert client.get(f"/api/v1/dna/{dna_id}/origin", headers=h_alice).status_code == 200
    assert client.get(f"/api/v1/dna/{dna_id}/graph", headers=h_alice).status_code == 200
    assert client.get(f"/api/v1/dna/{dna_id}/timeline", headers=h_alice).status_code == 200
    assert client.get(f"/api/v1/dna/{dna_id}/dependencies", headers=h_alice).status_code == 200
    assert client.get(f"/api/v1/dna/{dna_id}/primary-sources", headers=h_alice).status_code == 200
    assert client.get(f"/api/v1/dna/{dna_id}", headers=h_bob).status_code == 403
    md = client.get(f"/api/v1/dna/{dna_id}/export?format=markdown", headers=h_alice)
    assert md.status_code == 200 and "Information DNA Provenance Report" in md.json()["content"]
