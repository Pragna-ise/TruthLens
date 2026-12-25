"""
TruthLens 2.8 Per-Article Live News Emotion Intelligence & 22-Class Multi-Label Suite
-------------------------------------------------------------------------------------
Verifies ALL 12 acceptance scenarios:
  1. New English article (separate headline vs body, multi-label 22-class, 4 dimensions)
  2. New Kannada article
  3. Code-mixed article
  4. Insufficient text (never fabricates Neutral)
  5. Unsupported script/language (never fabricates Neutral)
  6. Text-only article (vocal & facial explicitly marked unavailable — never inferred from text)
  7. Article with associated audio (real WAV -> vocal prosody + 16-band spectrum + separate ASR)
  8. Article with associated video (real MP4 -> facial landmarks with timestamps)
  9. Duplicate/idempotent job prevention (single unique DB row; force=False skips recompute)
  10. Failed emotion model (status='failed' + error_message, never fabricated Neutral)
  11. Reprocessing existing article (force=True updates record)
  12. Multiple articles arriving concurrently (zero cross-article contamination)
  + Live News emotion filter, batch API, overview API, and 22-class taxonomy API.
"""

from __future__ import annotations

import math
import struct
import subprocess
import threading
import wave
from pathlib import Path
from unittest.mock import patch

import imageio_ffmpeg
import numpy as np
from fastapi.testclient import TestClient

from backend.app.db.database import TruthLensDatabase
from backend.app.main import app
from backend.app.services.article_emotion_service import ArticleEmotionService
from backend.app.services.emotion_service import EMOTION_CATEGORIES, EmotionService
from backend.app.services.live_news_service import LiveNewsService


def _write_wav(path: Path, secs: float = 2.5) -> None:
    sr = 16000
    n = int(sr * secs)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        frames = bytearray()
        for i in range(n):
            val = int(12000 * math.sin(2 * math.pi * 240.0 * i / sr))
            frames.extend(struct.pack("<h", val))
        wf.writeframes(bytes(frames))


def _write_mp4(path: Path) -> None:
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    cmd = [
        ffmpeg, "-y",
        "-f", "rawvideo", "-vcodec", "rawvideo", "-s", "160x120", "-pix_fmt", "rgb24", "-r", "8", "-i", "-",
        "-an", "-vcodec", "libx264", "-pix_fmt", "yuv420p", str(path),
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    assert proc.stdin is not None
    for i in range(12):
        arr = np.full((120, 160, 3), (30 + i * 8) % 255, dtype=np.uint8)
        proc.stdin.write(arr.tobytes())
    proc.stdin.close()
    proc.communicate()
    assert proc.returncode == 0


def test_22_class_multilabel_and_four_dimensions(tmp_path):
    tdb = TruthLensDatabase(f"sqlite:///{(tmp_path / 'emo22.db').as_posix()}")
    emo = EmotionService(database=tdb)
    assert len(EMOTION_CATEGORIES) == 22

    # Multi-label disaster report: Sadness + Fear + Sympathy/Compassion
    res_dis = emo.analyze_text_emotion(
        "A devastating landslide tragedy left victims mourning while severe flood warning sparked panic. "
        "Volunteers offered heartfelt condolences and humanitarian rescue aid."
    )
    assert res_dis["available"] is True
    assert len(res_dis["detected_emotions"]) >= 2
    assert any(e in res_dis["detected_emotions"] for e in ("Sadness", "Fear", "Compassion", "Sympathy"))
    assert set(res_dis["dimensions"].keys()) == {"sentiment", "emotion", "emotional_intensity", "subjectivity"}
    assert res_dis["sentence_progression"]["is_time_based_media_timeline"] is False

    # Multi-label rescue report: Fear + Relief + Compassion
    res_res = emo.analyze_text_emotion(
        "Emergency evacuation alarm triggered fear, but rescue volunteers safely averted disaster and brought immense relief."
    )
    assert len(res_res["detected_emotions"]) >= 2
    assert "Relief" in res_res["detected_emotions"] or "Compassion" in res_res["detected_emotions"]


def test_live_news_12_article_emotion_acceptance_scenarios(tmp_path):
    tdb = TruthLensDatabase(f"sqlite:///{(tmp_path / 'art_emo_12.db').as_posix()}")
    lns = LiveNewsService(database=tdb)
    aes = ArticleEmotionService(database=tdb)

    # 1. New English article with headline vs body tone difference
    lns.ingest_article_record(
        {
            "id": "ART-EN-01",
            "publisher": "Deccan Herald",
            "title": "SHOCKING flood warning! Citizens face emergency danger!",
            "summary": "The municipal board held a routine review meeting on Tuesday to publish updated drainage schedules.",
            "source_url": "https://deccanherald.example/en-01",
            "language": "en",
        },
        run_processing=False,
    )
    r_en = aes.analyze_article_textual("ART-EN-01", publish_events=False)
    assert r_en["analysis_status"] == "completed"
    assert r_en["headline_emotion"]["dominant_emotion"] in ("Fear", "Surprise")
    assert r_en["body_emotion"]["dominant_emotion"] == "Neutral"
    assert r_en["headline_body_comparison"]["tone_differs"] is True
    assert r_en["headline_body_comparison"]["headline_emotionally_intensified"] is True

    # 2. New Kannada article
    lns.ingest_article_record(
        {
            "id": "ART-KN-01",
            "publisher": "TV9 Kannada",
            "title": "ಭಾರೀ ಮಳೆ ಮತ್ತು ಪ್ರವಾಹದ ಭೀತಿ: ಜನರಲ್ಲಿ ಆತಂಕ ಮತ್ತು ದುಃಖ",
            "summary": "ಕರಾವಳಿ ಜಿಲ್ಲೆಗಳಲ್ಲಿ ಭೀತಿ ಮತ್ತು ನಷ್ಟದ ನಡುವೆ ಸ್ವಯಂಸೇವಕರು ಮಾನವೀಯ ನೆರವು ನೀಡಿದರು.",
            "source_url": "https://tv9kannada.example/kn-01",
            "language": "kn",
        },
        run_processing=False,
    )
    r_kn = aes.analyze_article_textual("ART-KN-01", publish_events=False)
    assert r_kn["analysis_status"] == "completed"
    assert r_kn["language"] == "kn"
    assert len(r_kn["detected_emotions"]) >= 2

    # 3. Code-mixed article
    lns.ingest_article_record(
        {
            "id": "ART-MIX-01",
            "publisher": "Public TV Kannada",
            "title": "Bengaluru commuters express ತೀವ್ರ ಆಕ್ರೋಶ and frustration over ಮೆಟ್ರೋ ವಿಳಂಬ",
            "summary": "Daily travelers raised anger ಮತ್ತು ಅಸಮಾಧಾನ over stalled ಬೆಂಗಳೂರು ಮೆಟ್ರೋ ಕಾಮಗಾರಿ.",
            "source_url": "https://publictv.example/mix-01",
            "language": "mixed",
        },
        run_processing=False,
    )
    r_mix = aes.analyze_article_textual("ART-MIX-01", publish_events=False)
    assert r_mix["analysis_status"] == "completed"
    assert r_mix["language"] == "mixed"
    assert any(e in r_mix["detected_emotions"] for e in ("Anger", "Frustration"))

    # 4. Article with insufficient text -> NEVER fabricates Neutral!
    lns.ingest_article_record(
        {
            "id": "ART-SHORT-01",
            "publisher": "Mint",
            "title": "Update",
            "summary": "TBD",
            "source_url": "https://livemint.example/short-01",
            "language": "en",
        },
        run_processing=False,
    )
    r_short = aes.analyze_article_textual("ART-SHORT-01", publish_events=False)
    assert r_short["analysis_status"] == "insufficient_text"
    assert r_short["dominant_emotion"] is None

    # 5. Article with unsupported language/script -> NEVER fabricates Neutral!
    lns.ingest_article_record(
        {
            "id": "ART-UNSUP-01",
            "publisher": "Global Wire",
            "title": "新闻报道重要事件更新消息内容说明",
            "summary": "这是一篇用于测试不支持语言的示例新闻报道内容。",
            "source_url": "https://wire.example/zh-01",
            "language": "zh",
        },
        run_processing=False,
    )
    r_unsup = aes.analyze_article_textual("ART-UNSUP-01", publish_events=False)
    assert r_unsup["analysis_status"] == "unsupported_language"
    assert r_unsup["dominant_emotion"] is None

    # 6. Article with NO audio or video -> vocal & facial explicitly unavailable (never inferred from text!)
    full_en = aes.get_article_emotion("ART-EN-01")
    assert full_en["vocal_emotion"]["analysis_status"] == "unavailable"
    assert full_en["facial_expression_estimate"]["analysis_status"] == "unavailable"
    assert full_en["truth_verdict_generated"] is False

    # 7 & 8. Article with associated audio & associated video
    wav_p = tmp_path / "news_clip.wav"
    mp4_p = tmp_path / "news_clip.mp4"
    _write_wav(wav_p)
    _write_mp4(mp4_p)
    full_media = aes.analyze_article_media("ART-EN-01", audio_path=wav_p, video_path=mp4_p)
    assert full_media["vocal_emotion"]["analysis_status"] == "completed"
    assert len(full_media["vocal_emotion"]["media_timeline"]["frequency_spectrum"]) == 16
    assert full_media["facial_expression_estimate"]["analysis_status"] == "completed"
    assert full_media["facial_expression_estimate"]["dominant_emotion"] is None  # Never maps faces to internal emotions!

    # 9. Duplicate/idempotent job prevention
    first_ts = r_en["analyzed_at"]
    r_en_again = aes.analyze_article_textual("ART-EN-01", force=False, publish_events=False)
    assert r_en_again["id"] == r_en["id"]
    assert r_en_again["analyzed_at"] == first_ts

    # 10. Failed emotion model -> status='failed' + error_message (never Neutral!)
    lns.ingest_article_record(
        {
            "id": "ART-FAIL-01",
            "publisher": "NDTV",
            "title": "Parliament opens winter session with key bills",
            "summary": "Lawmakers assembled in New Delhi to discuss legislation.",
            "source_url": "https://ndtv.example/fail-01",
            "language": "en",
        },
        run_processing=False,
    )
    with patch.object(aes.emotion_engine, "analyze_article_emotion", side_effect=RuntimeError("Simulated model crash")):
        r_fail = aes.analyze_article_textual("ART-FAIL-01", force=True, publish_events=False)
    assert r_fail["analysis_status"] == "failed"
    assert "RuntimeError" in (r_fail["error_message"] or "")
    assert r_fail["dominant_emotion"] is None

    # 11. Reprocessing failed/existing article recovers cleanly
    r_retry = aes.analyze_article_textual("ART-FAIL-01", force=True, publish_events=False)
    assert r_retry["analysis_status"] == "completed"

    # 12. Concurrent ingestion & emotion analysis across multiple articles
    def _ingest_and_analyze(idx: int):
        aid = f"ART-CONC-{idx}"
        lns.ingest_article_record(
            {
                "id": aid,
                "publisher": f"Publisher {idx}",
                "title": f"Bengaluru team celebrates historic victory and pride #{idx}",
                "summary": f"Residents expressed joy and hope after achievement #{idx}.",
                "source_url": f"https://pub{idx}.example/story-{idx}",
                "language": "en",
            },
            run_processing=False,
        )
        aes.analyze_article_textual(aid, publish_events=False)

    threads = [threading.Thread(target=_ingest_and_analyze, args=(i,)) for i in range(6)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()

    # Verify each concurrent article has its own distinct record & overview reflects real DB counts
    batch = aes.get_batch_article_emotions([f"ART-CONC-{i}" for i in range(6)])
    assert len(batch) == 6
    for i in range(6):
        assert batch[f"ART-CONC-{i}"]["analysis_status"] == "completed"
        assert batch[f"ART-CONC-{i}"]["dominant_emotion"] in ("Joy", "Pride", "Hope")

    # Verify Live News emotion filter uses real persisted records
    filtered = lns.list_news(emotion="Joy")
    assert filtered["total"] >= 6

    ov = aes.get_live_news_emotion_overview()
    assert ov["analyzed_completed"] >= 9
    assert ov["insufficient_text_count"] == 1
    assert ov["unsupported_language_count"] == 1
    assert ov["modality_coverage"]["multimodal_articles"] == 1


def test_live_news_emotion_and_taxonomy_api_endpoints():
    client = TestClient(app)

    r_tax = client.get("/api/v1/emotion/taxonomy")
    assert r_tax.status_code == 200
    assert r_tax.json()["total_categories"] == 22

    r_ov = client.get("/api/v1/news/emotion/overview")
    assert r_ov.status_code == 200
    ov = r_ov.json()
    assert ov["taxonomy_size"] == 22
    assert ov["analyzed_completed"] > 0

    r_list = client.get("/api/v1/news?page_size=3")
    assert r_list.status_code == 200
    items = r_list.json()["items"]
    assert len(items) > 0
    assert "article_emotion" in items[0]

    aid = items[0]["id"]
    r_one = client.get(f"/api/v1/news/{aid}/emotion")
    assert r_one.status_code == 200
    assert r_one.json()["truth_verdict_generated"] is False
    assert r_one.json()["vocal_emotion"]["analysis_status"] == "unavailable"

    r_mod = client.get(f"/api/v1/news/{aid}/emotion/textual")
    assert r_mod.status_code == 200
    assert r_mod.json()["modality"] == "textual"

    r_batch = client.post("/api/v1/news/emotion/batch", json={"article_ids": [aid]})
    assert r_batch.status_code == 200
    assert aid in r_batch.json()["items"]
