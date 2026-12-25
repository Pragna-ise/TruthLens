"""
TruthLens 2.8 Information DNA Guided 3-Mode Input Workspace Acceptance Suite
----------------------------------------------------------------------------
Covers ALL 12 required acceptance scenarios:
  1. Valid article URL
  2. Inaccessible URL (and SSRF loopback rejection)
  3. Complete article text (with optional publisher/date)
  4. Specific event description
  5. Broad, vague topic ("politics", "sports", "technology")
  6. English story
  7. Kannada story
  8. Code-mixed story
  9. No matching database articles (never fabricates fake provenance)
  10. Several related articles
  11. Duplicate and syndicated articles
  12. Earliest discovered report without a confirmed original source
"""

from __future__ import annotations

from unittest.mock import MagicMock, patch

from fastapi.testclient import TestClient

from backend.app.db.database import TruthLensDatabase
from backend.app.main import app
from backend.app.services.information_dna_service import InformationDnaService
from backend.app.services.live_news_service import LiveNewsService


def _seed_bridge_and_metro_corpus(lns: LiveNewsService) -> None:
    articles = [
        {
            "id": "DNA-SEED-1",
            "publisher": "Deccan Herald",
            "title": "Karnataka bridge collapse reported near Belagavi highway",
            "summary": "PTI: Officials confirmed a bridge collapse near Belagavi in Karnataka on December 20, 2026 during heavy rain.",
            "source_url": "https://deccanherald.example/belagavi-bridge-1",
            "published_at": "2026-12-20T07:30:00+00:00",
            "language": "en",
        },
        {
            "id": "DNA-SEED-2",
            "publisher": "The Hindu",
            "title": "Karnataka bridge collapse near Belagavi highway disrupts traffic",
            "summary": "PTI: Officials confirmed a bridge collapse near Belagavi in Karnataka on December 20, 2026 during heavy rain.",
            "source_url": "https://thehindu.example/belagavi-bridge-2",
            "published_at": "2026-12-20T08:15:00+00:00",
            "language": "en",
        },
        {
            "id": "DNA-SEED-3",
            "publisher": "Indian Express",
            "title": "Independent safety probe ordered after Belagavi bridge collapse in Karnataka",
            "summary": "State PWD engineers visited Belagavi after the bridge collapse in Karnataka and interviewed local commuters.",
            "source_url": "https://indianexpress.example/belagavi-bridge-3",
            "published_at": "2026-12-20T10:00:00+00:00",
            "language": "en",
        },
        {
            "id": "DNA-SEED-KN",
            "publisher": "TV9 Kannada",
            "title": "ಕರ್ನಾಟಕದ ಬೆಳಗಾವಿ ಬಳಿ ಸೇತುವೆ ಕುಸಿತ: ಸಂಚಾರ ಅಸ್ತವ್ಯಸ್ತ",
            "summary": "ಬೆಳಗಾವಿ ಹೆದ್ದಾರಿಯಲ್ಲಿ ಭಾರೀ ಮಳೆಯಿಂದ ಸೇತುವೆ ಕುಸಿತ ಸಂಭವಿಸಿದ್ದು ಕರ್ನಾಟಕ ಅಧಿಕಾರಿಗಳು ಪರಿಶೀಲನೆ ನಡೆಸಿದ್ದಾರೆ.",
            "source_url": "https://tv9kannada.example/belagavi-bridge-kn",
            "published_at": "2026-12-20T09:10:00+00:00",
            "language": "kn",
        },
    ]
    for a in articles:
        lns.ingest_article_record(a, run_processing=False)


def test_dna_all_12_acceptance_scenarios(tmp_path):
    tdb = TruthLensDatabase(f"sqlite:///{(tmp_path / 'dna12.db').as_posix()}")
    lns = LiveNewsService(database=tdb)
    _seed_bridge_and_metro_corpus(lns)
    dna = InformationDnaService(database=tdb)

    # 1. Valid article URL (mocked accessible HTML)
    html_ok = (
        "<html><head><title>Belagavi bridge collapse in Karnataka triggers highway diversion</title>"
        "<meta property='article:published_time' content='2026-12-20T11:30:00Z'></head>"
        "<body><p>A bridge collapse near Belagavi in Karnataka forced major traffic diversions while PWD inspectors examined the piers.</p></body></html>"
    )

    def _fake_ok(url, **kwargs):
        if url.endswith("/robots.txt"):
            return MagicMock(status_code=404, text="")
        return MagicMock(status_code=200, url=url, headers={"content-type": "text/html"}, text=html_ok)

    with patch("backend.app.services.information_dna_service.safe_http_get", side_effect=_fake_ok), \
         patch("backend.app.services.multimodal_verification_service.safe_http_get", side_effect=_fake_ok):
        r_url = dna.trace_story_from_input(input_mode="url", url="https://mint.example.org/belagavi-bridge")
    assert r_url["status"] == "completed"
    assert r_url["preview"]["url_extraction"]["status"] == "ok"
    assert r_url["preview"]["total_matching_articles"] >= 2

    # 2. Inaccessible URL (HTTP 403 -> clean failure with manual fallback; SSRF loopback -> 400)
    def _fake_403(url, **kwargs):
        if url.endswith("/robots.txt"):
            return MagicMock(status_code=404, text="")
        return MagicMock(status_code=403, url=url, headers={"content-type": "text/html"}, text="Forbidden")

    with patch("backend.app.services.information_dna_service.safe_http_get", side_effect=_fake_403), \
         patch("backend.app.services.multimodal_verification_service.safe_http_get", side_effect=_fake_403):
        r_inacc = dna.trace_story_from_input(input_mode="url", url="https://paywall.example.org/story-99")
    assert r_inacc["status"] == "url_extraction_failed"
    assert r_inacc["preview"]["url_extraction"]["manual_fallback_available"] is True

    try:
        dna.trace_story_from_input(input_mode="url", url="http://127.0.0.1:8000/api/v1/system/status")
        assert False, "SSRF loopback URL must be blocked"
    except Exception as exc:
        assert getattr(exc, "status_code", 0) == 400

    # 3. Complete article text (with optional publisher/date)
    r_txt = dna.trace_story_from_input(
        input_mode="text",
        text="Officials confirmed a bridge collapse near Belagavi in Karnataka disrupted highway travel and prompted an urgent engineering review.",
        publisher="NDTV",
        published_at="2026-12-20T12:00:00Z",
    )
    assert r_txt["status"] == "completed"
    assert r_txt["independence_analysis"]["articles_retrieved"] >= 3

    # 4, 6, 10, 11, 12. Specific English event description -> several related + syndicated + earliest discovered without confirmed original!
    r_desc = dna.trace_story_from_input(
        input_mode="description",
        description="A bridge collapse was reported in Karnataka near Belagavi. Find related reports, identify the earliest discovered publication, compare publishers and trace possible syndication.",
    )
    assert r_desc["status"] == "completed"
    assert r_desc["preview"]["detected_language"]["code"] == "en"
    assert r_desc["independence_analysis"]["articles_retrieved"] >= 3
    assert r_desc["independence_analysis"]["suspected_syndicated_reports"] >= 1
    assert r_desc["origin_discovery"]["origin_status"] == "earliest_discovered_report"
    assert r_desc["origin_discovery"]["origin_publisher"] == "Deccan Herald"

    # 5. Broad, vague topics rejected cleanly
    for vague in ("politics", "sports", "technology"):
        prev = dna.preview_story_matches(input_mode="description", description=vague)
        assert prev["valid"] is False
        assert prev["is_too_broad"] is True
        try:
            dna.trace_story_from_input(input_mode="description", description=vague)
            assert False, f"Broad topic '{vague}' must be rejected"
        except Exception as exc:
            assert getattr(exc, "status_code", 0) == 400

    # 7. Kannada story
    prev_kn = dna.preview_story_matches(
        input_mode="text",
        text="ಕರ್ನಾಟಕದ ಬೆಳಗಾವಿ ಹೆದ್ದಾರಿಯಲ್ಲಿ ಸೇತುವೆ ಕುಸಿತ ಸಂಭವಿಸಿದ್ದು ಅಧಿಕಾರಿಗಳು ಸ್ಥಳ ಪರಿಶೀಲನೆ ನಡೆಸಿದ್ದಾರೆ.",
    )
    assert prev_kn["valid"] is True
    assert prev_kn["detected_language"]["code"] == "kn"
    assert prev_kn["total_matching_articles"] >= 1

    # 8. Code-mixed story
    prev_mix = dna.preview_story_matches(
        input_mode="text",
        text="Karnataka Belagavi ಬಳಿ ಸೇತುವೆ ಕುಸಿತ bridge collapse disrupted highway ಸಂಚಾರ near Belagavi.",
    )
    assert prev_mix["valid"] is True
    assert prev_mix["detected_language"]["code"] == "mixed"
    assert prev_mix["total_matching_articles"] >= 2

    # 9. No matching database articles -> NEVER fabricates results!
    r_none = dna.trace_story_from_input(
        input_mode="description",
        description="An underwater crystalline dome opened on Jupiter moon Europa in December 2099 with 500 astronauts.",
    )
    assert r_none["status"] == "insufficient_database_records"
    assert r_none["origin_discovery"]["origin_status"] == "ORIGIN_NOT_ESTABLISHED"
    assert r_none["independence_analysis"]["articles_retrieved"] == 0
    assert r_none["provenance_graph"]["edges"] == []


def test_dna_guided_api_endpoints():
    client = TestClient(app)

    r_vague = client.post("/api/v1/dna/preview-match", json={"input_mode": "description", "description": "politics"})
    assert r_vague.status_code == 200
    assert r_vague.json()["valid"] is False
    assert r_vague.json()["is_too_broad"] is True

    r_vague_trace = client.post("/api/v1/dna/trace", json={"input_mode": "description", "description": "sports"})
    assert r_vague_trace.status_code == 400

    r_none = client.post(
        "/api/v1/dna/trace",
        json={
            "input_mode": "description",
            "description": "A fictional subterranean volcano erupted inside Neptune rings during November 2098.",
        },
    )
    assert r_none.status_code == 200
    assert r_none.json()["status"] == "insufficient_database_records"
    assert r_none.json()["origin_discovery"]["origin_status"] == "ORIGIN_NOT_ESTABLISHED"
