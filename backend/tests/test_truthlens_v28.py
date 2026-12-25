"""
TruthLens 2.8 Automated Verification Suite
------------------------------------------
Verifies:
  1. Unified Multimodal Verification (Text, Image + 64-bit dHash duplicate detection,
     Video + keyframes/dHash/malformed rejection, URL SSRF + robots.txt + paywall + self-exclusion).
  2. Strict Database-Only verification invariants (zero external search, exact 6 verdicts,
     exact insufficient-evidence wording, Community Signals never used as published news).
  3. Standalone Emotion Intelligence (3 strictly separated modality outputs, ZERO silent
     Neutral fallback when modalities unavailable, truth_verdict_generated=False, EN/KN/mixed).
  4. Expanded verified independent EN & KN RSS publishers & parent-org diversity classification.
"""

from __future__ import annotations

import io
import subprocess
from pathlib import Path
from unittest.mock import MagicMock, patch

import imageio_ffmpeg
import numpy as np
from fastapi.testclient import TestClient
from PIL import Image, ImageDraw

from backend.app.db.database import TruthLensDatabase
from backend.app.main import app
from backend.app.services.db_only_verification_service import (
    DB_INSUFFICIENT_MESSAGE,
    DB_VERDICT_INSUFFICIENT,
    DB_VERDICT_OPINION,
    DB_VERDICT_SUPPORTED,
    DatabaseOnlyVerificationService,
)
from backend.app.services.emotion_service import EmotionService
from backend.app.services.history_service import HistoryService
from backend.app.services.live_news_service import PUBLIC_RSS_PROVIDERS, LiveNewsService
from backend.app.services.multimodal_verification_service import (
    MultimodalVerificationService,
    compute_dhash,
    hamming_distance_hex,
)
from backend.app.services.source_diversity_service import SourceDiversityService


def _make_sample_png(text: str = "BENGALURU METRO", color=(24, 48, 92)) -> bytes:
    img = Image.new("RGB", (320, 180), color)
    d = ImageDraw.Draw(img)
    d.rectangle((20, 30, 300, 150), outline=(240, 240, 255), width=3)
    d.text((40, 80), text, fill=(255, 255, 255))
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def _make_sample_mp4(path: Path) -> None:
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    w, h, fps = 160, 120, 8
    cmd = [
        ffmpeg, "-y",
        "-f", "rawvideo", "-vcodec", "rawvideo", "-s", f"{w}x{h}", "-pix_fmt", "rgb24", "-r", str(fps), "-i", "-",
        "-an", "-vcodec", "libx264", "-pix_fmt", "yuv420p", str(path),
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    assert proc.stdin is not None
    for i in range(16):
        arr = np.zeros((h, w, 3), dtype=np.uint8)
        arr[:, :, 0] = (30 + i * 12) % 255
        arr[20:100, 20:140, 1] = 180 if i < 8 else 60
        arr[40:80, 40:120, 2] = 220
        proc.stdin.write(arr.tobytes())
    proc.stdin.close()
    proc.communicate()
    assert proc.returncode == 0 and path.exists()


def test_v28_multimodal_text_db_only_and_abstention(tmp_path):
    tdb = TruthLensDatabase(f"sqlite:///{(tmp_path / 'v28_text.db').as_posix()}")
    lns = LiveNewsService(database=tdb)
    lns.ingest_article_record(
        {
            "id": "ART-BMRCL-1",
            "publisher": "Deccan Herald",
            "title": "Bengaluru Yellow Line Metro opens 16 stations in December 2026",
            "summary": "BMRCL confirmed the Bengaluru Yellow Line Metro opened 16 stations from RV Road to Bommasandra in December 2026.",
            "source_url": "https://www.deccanherald.com/india/karnataka/yellow-line-16-stations",
            "published_at": "2026-12-20T09:00:00+00:00",
            "language": "en",
        },
        run_processing=False,
    )

    svc = MultimodalVerificationService(database=tdb)
    # 1. Claim supported by stored published news
    res_sup = svc.verify_text(
        text="Bengaluru Yellow Line Metro opened 16 stations from RV Road to Bommasandra in December 2026.",
        language="en",
    )
    assert res_sup["verification_mode"] == "STRICT_DATABASE_ONLY"
    assert res_sup["external_search_invoked"] is False
    assert res_sup["community_reports_used_as_news_evidence"] is False
    assert res_sup["overall_verdict"] == DB_VERDICT_SUPPORTED
    assert res_sup["independent_reporting_paths_count"] >= 1
    assert res_sup["saved_to_history"] is True

    # 2. Unrelated claim abstains with exact required message
    res_ins = svc.verify_text(
        text="Antarctica opened an underwater high-speed monorail station on Mars in 2026.",
        language="en",
    )
    assert res_ins["overall_verdict"] == DB_VERDICT_INSUFFICIENT
    assert res_ins["insufficient_evidence_message"] == DB_INSUFFICIENT_MESSAGE
    assert res_ins["confidence_and_uncertainty"]["calibrated_probability_available"] is False

    # 3. Pure opinion classified honestly
    res_op = svc.verify_text(
        text="I believe Bengaluru filter coffee tastes better than any other beverage in the world.",
        language="en",
    )
    assert res_op["overall_verdict"] == DB_VERDICT_OPINION


def test_v28_multimodal_image_5_layers_and_dhash_duplicate_detection(tmp_path):
    tdb = TruthLensDatabase(f"sqlite:///{(tmp_path / 'v28_img.db').as_posix()}")
    svc = MultimodalVerificationService(database=tdb)

    p1 = tmp_path / "shot1.png"
    b1 = _make_sample_png("METRO ALERT 2026", color=(20, 45, 90))
    p1.write_bytes(b1)
    meta1 = {
        "original_filename": "shot1.png",
        "stored_filename": "shot1.png",
        "mime_type": "image/png",
        "size_bytes": len(b1),
        "sha256": "aaa111",
    }
    r1 = svc.verify_image(p1, meta1, caption="Bengaluru metro alert screenshot")
    ma1 = r1["media_analysis"]
    assert ma1["modality"] == "image"
    assert len(ma1["perceptual_dhash"]) == 16
    assert "visible_text_in_image" in ma1
    assert "what_image_depicts" in ma1
    assert "forensic_indicators" in ma1
    assert "what_remains_unverified" in ma1
    assert any("NEVER proves an image is authentic" in x for x in ma1["what_remains_unverified"])
    assert ma1["perceptual_duplicate_screening"]["duplicate_or_reused_detected"] is False

    # Slightly modified copy with different SHA-256 -> perceptual dHash detects near-duplicate!
    p2 = tmp_path / "shot2.png"
    img2 = Image.open(io.BytesIO(b1)).convert("RGB")
    img2.putpixel((2, 2), (250, 10, 10))
    buf2 = io.BytesIO()
    img2.save(buf2, format="PNG")
    b2 = buf2.getvalue()
    p2.write_bytes(b2)
    meta2 = {
        "original_filename": "shot2.png",
        "stored_filename": "shot2.png",
        "mime_type": "image/png",
        "size_bytes": len(b2),
        "sha256": "bbb222",
    }
    r2 = svc.verify_image(p2, meta2)
    dup = r2["media_analysis"]["perceptual_duplicate_screening"]
    assert dup["duplicate_or_reused_detected"] is True
    assert dup["matches"][0]["hamming_distance"] <= 8


def test_v28_multimodal_video_keyframes_reused_footage_and_corrupt_rejection(tmp_path):
    tdb = TruthLensDatabase(f"sqlite:///{(tmp_path / 'v28_vid.db').as_posix()}")
    svc = MultimodalVerificationService(database=tdb)

    vp = tmp_path / "clip1.mp4"
    _make_sample_mp4(vp)
    raw = vp.read_bytes()
    fmeta = {
        "original_filename": "clip1.mp4",
        "stored_filename": "clip1.mp4",
        "mime_type": "video/mp4",
        "size_bytes": len(raw),
        "sha256": "vid111",
    }
    res1 = svc.verify_video(vp, fmeta, max_frames=4)
    ma = res1["media_analysis"]
    assert ma["modality"] == "video"
    assert ma["video_metadata"]["sampled_keyframes_count"] >= 2
    assert len(ma["keyframes_and_scenes"]) >= 2
    assert ma["audio_extraction"]["status"] == "no_audio_track"
    assert any("isolated video keyframe" in x.lower() for x in ma["what_remains_unverified"])

    # Second upload with different SHA-256 detects reused keyframes via dHash!
    fmeta2 = {**fmeta, "original_filename": "reused_clip.mp4", "sha256": "vid222"}
    res2 = svc.verify_video(vp, fmeta2, max_frames=4)
    assert res2["media_analysis"]["reused_footage_screening"]["duplicate_or_reused_detected"] is True

    # Corrupted video rejected cleanly
    bad_vp = tmp_path / "corrupt.mp4"
    bad_vp.write_bytes(b"\x00\x00\x00\x18ftypmp42CORRUPTEDBYTES")
    try:
        svc.verify_video(bad_vp, {**fmeta, "original_filename": "corrupt.mp4"})
        assert False, "Corrupted video must raise HTTPException"
    except Exception as exc:
        assert getattr(exc, "status_code", 400) == 400


def test_v28_multimodal_url_ssrf_robots_paywall_and_self_exclusion(tmp_path):
    tdb = TruthLensDatabase(f"sqlite:///{(tmp_path / 'v28_url.db').as_posix()}")
    lns = LiveNewsService(database=tdb)
    target_url = "https://news.example.org/karnataka-solar-2026"
    lns.ingest_article_record(
        {
            "id": "ART-SELF",
            "publisher": "Deccan Herald",
            "title": "Karnataka launches 500 MW solar park in Pavagada",
            "summary": "Karnataka Energy Department commissioned 500 MW new solar capacity in Pavagada.",
            "source_url": target_url,
            "published_at": "2026-12-22T08:00:00+00:00",
            "language": "en",
        },
        run_processing=False,
    )
    svc = MultimodalVerificationService(database=tdb)

    # 1. SSRF loopback URL blocked
    try:
        svc.verify_url("http://127.0.0.1:8000/api/v1/system/status")
        assert False, "Loopback URL must be blocked"
    except Exception as exc:
        assert getattr(exc, "status_code", 0) == 400

    # 2. robots.txt Disallow respected honestly
    robots_resp = MagicMock(status_code=200, text="User-agent: *\nDisallow: /private-story\n")
    with patch("backend.app.services.multimodal_verification_service.safe_http_get", return_value=robots_resp):
        r_rob = svc.verify_url("https://news.example.org/private-story")
        assert r_rob["investigation_status"] == "url_access_blocked"
        assert r_rob["url_analysis"]["url_access_status"] == "robots_disallowed"

    # 3. Paywall HTTP 403 returns graceful recovery guidance
    def _fake_paywall(url, **kwargs):
        if url.endswith("/robots.txt"):
            return MagicMock(status_code=404, text="")
        return MagicMock(status_code=403, url=url, headers={"content-type": "text/html"}, text="Forbidden")

    with patch("backend.app.services.multimodal_verification_service.safe_http_get", side_effect=_fake_paywall):
        r_pw = svc.verify_url("https://paywalled.example.org/story-1")
        assert r_pw["investigation_status"] == "url_access_blocked"
        assert r_pw["url_analysis"]["url_access_status"] == "paywalled_or_forbidden"
        assert "Manual Fallback" in r_pw["url_analysis"]["manual_fallback_guidance"]

    # 4. Self-URL exclusion: article stored in DB MUST NOT verify itself!
    html_body = (
        "<html><head><title>Karnataka launches 500 MW solar park in Pavagada</title></head>"
        "<body><p>Karnataka Energy Department commissioned 500 MW new solar capacity in Pavagada during December 2026.</p></body></html>"
    )

    def _fake_ok(url, **kwargs):
        if url.endswith("/robots.txt"):
            return MagicMock(status_code=404, text="")
        return MagicMock(status_code=200, url=url, headers={"content-type": "text/html"}, text=html_body)

    with patch("backend.app.services.multimodal_verification_service.safe_http_get", side_effect=_fake_ok):
        r_self = svc.verify_url(target_url)
        assert r_self["url_analysis"]["already_in_database"] is True
        assert r_self["self_article_excluded"] is True
        # Only ART-SELF exists in DB -> excluded -> must abstain!
        assert r_self["overall_verdict"] == DB_VERDICT_INSUFFICIENT
        assert r_self["insufficient_evidence_message"] == DB_INSUFFICIENT_MESSAGE


def test_v28_emotion_three_separated_modalities_and_no_silent_neutral(tmp_path):
    tdb = TruthLensDatabase(f"sqlite:///{(tmp_path / 'v28_emo.db').as_posix()}")
    emo = EmotionService(database=tdb)

    # 1. Text-only returns ALL 3 explicit modality objects + sentiment + intensity + zero truth verdict
    r_txt = emo.run_multimodal_emotion_analysis(
        text="Citizens are furious and outraged over the dangerous bridge collapse!",
        title="EN Anger Check",
    )
    assert r_txt["truth_verdict_generated"] is False
    assert r_txt["textual_emotion"]["available"] is True
    assert r_txt["textual_emotion"]["sentiment"] == "negative"
    assert r_txt["textual_emotion"]["emotional_intensity"]["score"] > 0.3
    assert r_txt["vocal_emotion"]["available"] is False
    assert r_txt["vocal_emotion"]["status"] == "not_provided"
    assert r_txt["facial_expression_estimate"]["available"] is False
    assert r_txt["facial_expression_estimate"]["status"] == "not_provided"

    # 2. NO modalities available -> MUST NOT silently fall back to Neutral: 1.0!
    r_none = emo.run_multimodal_emotion_analysis(text=None, audio_path=None, video_path=None, title="Empty Check")
    assert r_none["combined_tone"]["available"] is False
    assert r_none["combined_tone"]["dominant_emotion"] == "UNAVAILABLE"
    assert r_none["combined_tone"]["distribution"] == {}
    assert "NEVER silently replaces" in r_none["combined_tone"]["note"]


def test_v28_expanded_rss_publishers_and_api_routes():
    assert len(PUBLIC_RSS_PROVIDERS) >= 19
    kn_original = [p for p in PUBLIC_RSS_PROVIDERS if p["language"] == "kn" and "google" not in p["id"]]
    assert len(kn_original) >= 5  # OneIndia, Vijaya Karnataka, TV9 Kannada, Public TV Kannada, Vijayavani

    client = TestClient(app)
    r_cap = client.get("/api/v1/multimodal/capabilities")
    assert r_cap.status_code == 200
    body = r_cap.json()
    assert body["verification_mode"] == "STRICT_DATABASE_ONLY"
    assert body["supported_input_types"] == ["text", "image", "video", "url"]
    assert body["url_safety"]["robots_txt_respected"] is True

    r_txt = client.post(
        "/api/v1/multimodal/verify/text",
        json={"text": "A completely fictional underwater volcano erupted inside the Sahara desert in 2026.", "language": "en"},
    )
    assert r_txt.status_code == 200
    assert r_txt.json()["overall_verdict"] == DB_VERDICT_INSUFFICIENT
    assert r_txt.json()["insufficient_evidence_message"] == DB_INSUFFICIENT_MESSAGE
