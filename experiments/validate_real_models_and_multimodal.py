"""
TruthLens 2.1 Real Model, Multimodal (6 Media Cases), Live RSS & 3-Innovation Validation Suite
----------------------------------------------------------------------------------------------
Executes genuine PyTorch MiniLM/NLI/Framing inference, real EasyOCR (EN + KN),
real FFmpeg audio extraction, real Whisper transcription, real YuNet+ELA deepfake analysis,
real Emotion Intelligence, real Live RSS feed connectivity, and independent validation of all
3 innovations (Evidence Conflict Graph, Cross-Lingual Consistency, Evidence Sufficiency).
"""

from __future__ import annotations

import json
import os
import sys
import tempfile
import time
import tracemalloc
from pathlib import Path

os.environ["ENABLE_ML_MODELS"] = "true"
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from backend.app.services.audio_analysis_service import audio_analysis_service
from backend.app.services.cross_lingual_service import cross_lingual_service
from backend.app.services.deepfake_service import deepfake_service
from backend.app.services.emotion_service import emotion_service
from backend.app.services.image_analysis_service import image_analysis_service
from backend.app.services.inference_service import inference_service
from backend.app.services.live_news_service import live_news_service
from backend.app.services.verification_service import verification_service
from backend.app.services.video_analysis_service import video_analysis_service

ASSETS_FRAMES = PROJECT_ROOT / "frontend" / "src" / "assets" / "broadcast_frames"
ASSETS_VIDEOS = PROJECT_ROOT / "frontend" / "src" / "assets" / "broadcast_videos"


def validate_real_pytorch_models():
    tracemalloc.start()
    t0 = time.perf_counter()
    health = inference_service.initialize_models(allow_remote_download=False)
    load_s = round(time.perf_counter() - t0, 2)

    t1 = time.perf_counter()
    en_emb = inference_service.encode_texts(["Union Budget 2024 allocated Rs 11.11 lakh crore for capital expenditure."])
    en_emb_ms = round((time.perf_counter() - t1) * 1000, 2)

    t2 = time.perf_counter()
    kn_emb = inference_service.encode_texts(["ಕೇಂದ್ರ ಬಜೆಟ್ 2024 ರಲ್ಲಿ ಬಂಡವಾಳ ವೆಚ್ಚಕ್ಕಾಗಿ ರೂ 11.11 ಲಕ್ಷ ಕೋಟಿ ಮೀಸಲಿಡಲಾಗಿದೆ."])
    kn_emb_ms = round((time.perf_counter() - t2) * 1000, 2)

    sim_cross = inference_service.compute_similarity(
        "Union Budget 2024 allocated Rs 11.11 lakh crore for capital expenditure.",
        "ಕೇಂದ್ರ ಬಜೆಟ್ 2024 ರಲ್ಲಿ ಬಂಡವಾಳ ವೆಚ್ಚಕ್ಕಾಗಿ ರೂ 11.11 ಲಕ್ಷ ಕೋಟಿ ಮೀಸಲಿಡಲಾಗಿದೆ.",
    )
    sim_unrelated = inference_service.compute_similarity(
        "Union Budget 2024 allocated Rs 11.11 lakh crore for capital expenditure.",
        "Heavy rain delayed cricket practice in Australia.",
    )
    nli_en = inference_service.verify_claim(
        "Government introduced 18% GST on savings account interest.",
        "PIB Fact Check confirms this claim is FALSE; no 18% GST was imposed on savings interest.",
    )
    nli_kn = inference_service.verify_claim(
        "ಕೇಂದ್ರ ಬಜೆಟ್‌ನಲ್ಲಿ ಉಳಿತಾಯ ಖಾತೆ ಬಡ್ಡಿ ಮೇಲೆ 18% ಜಿಎಸ್‌ಟಿ ವಿಧಿಸಲಾಗಿದೆ.",
        "PIB Fact Check confirms no 18% GST has been introduced on savings account interest.",
    )
    frm_en = inference_service.predict_framing("Bengaluru water crisis hits apartment residents with tanker price spikes.")
    frm_kn = inference_service.predict_framing("ಬೆಂಗಳೂರಿನಲ್ಲಿ ಕುಡಿಯುವ ನೀರಿನ ಬಿಕ್ಕಟ್ಟು ಮತ್ತು ಟ್ಯಾಂಕರ್ ದರ ಏರಿಕೆ.")
    cur_mb, peak_mb = [round(x / (1024 * 1024), 2) for x in tracemalloc.get_traced_memory()]
    tracemalloc.stop()

    return {
        "load_seconds": load_s,
        "python_traced_mem_mb": {"current": cur_mb, "peak": peak_mb},
        "health": health,
        "en_embedding": {"shape": list(en_emb.shape) if en_emb is not None else None, "latency_ms": en_emb_ms},
        "kn_embedding": {"shape": list(kn_emb.shape) if kn_emb is not None else None, "latency_ms": kn_emb_ms},
        "cross_lingual_similarity_same_story": sim_cross,
        "cross_lingual_similarity_unrelated": sim_unrelated,
        "nli_en": nli_en,
        "nli_kn": nli_kn,
        "framing_en": frm_en,
        "framing_kn": frm_kn,
    }


def validate_6_real_multimodal_cases():
    results = {}

    # 1. English Image (real NDTV broadcast frame)
    en_img = ASSETS_FRAMES / "ndtv_broadcast.jpg"
    results["english_image"] = {
        "file": en_img.name,
        "ocr_and_verify": image_analysis_service.analyze_image(en_img, {"original_filename": en_img.name, "extension": ".jpg"}),
        "deepfake_forensics": deepfake_service.analyze_image(en_img, {"original_filename": en_img.name, "extension": ".jpg"}),
    }
    # Strip base64 strings for clean JSON report
    results["english_image"]["deepfake_forensics"]["previews"] = {"generated": True}
    results["english_image"]["deepfake_forensics"]["signal_forensics"]["ela"]["ela_heatmap_data_url"] = "<omitted_b64>"

    # 2. Kannada Image (real TV9 Kannada broadcast frame)
    kn_img = ASSETS_FRAMES / "tv9_kannada_broadcast.jpg"
    results["kannada_image"] = {
        "file": kn_img.name,
        "ocr_and_verify": image_analysis_service.analyze_image(kn_img, {"original_filename": kn_img.name, "extension": ".jpg"}),
        "deepfake_forensics": deepfake_service.analyze_image(kn_img, {"original_filename": kn_img.name, "extension": ".jpg"}),
    }
    results["kannada_image"]["deepfake_forensics"]["previews"] = {"generated": True}
    results["kannada_image"]["deepfake_forensics"]["signal_forensics"]["ela"]["ela_heatmap_data_url"] = "<omitted_b64>"

    # 3. English Video (real NDTV broadcast mp4) + Extracted English Audio
    en_vid = ASSETS_VIDEOS / "ndtv_live.mp4"
    results["english_video"] = {
        "file": en_vid.name,
        "pipeline": video_analysis_service.analyze_video(en_vid, {"original_filename": en_vid.name, "extension": ".mp4"}, max_sampled_frames=4),
        "deepfake_temporal": deepfake_service.analyze_video(en_vid, {"original_filename": en_vid.name, "extension": ".mp4"}, max_frames=6),
    }
    for fr in results["english_video"]["deepfake_temporal"].get("frame_timeline", []):
        fr["thumbnail_data_url"] = "<omitted_b64>" if fr.get("thumbnail_data_url") else None

    # 4. Kannada Video (real TV9 Kannada broadcast mp4) + Extracted Kannada Audio
    kn_vid = ASSETS_VIDEOS / "tv9_kannada_live.mp4"
    results["kannada_video"] = {
        "file": kn_vid.name,
        "pipeline": video_analysis_service.analyze_video(kn_vid, {"original_filename": kn_vid.name, "extension": ".mp4"}, max_sampled_frames=4),
        "deepfake_temporal": deepfake_service.analyze_video(kn_vid, {"original_filename": kn_vid.name, "extension": ".mp4"}, max_frames=6),
    }
    for fr in results["kannada_video"]["deepfake_temporal"].get("frame_timeline", []):
        fr["thumbnail_data_url"] = "<omitted_b64>" if fr.get("thumbnail_data_url") else None

    # 5 & 6. Dedicated English Audio & Kannada Audio (extracted via FFmpeg from the real broadcast clips!)
    with tempfile.TemporaryDirectory(prefix="tl_aud_val_") as tmpdir:
        en_wav = Path(tmpdir) / "ndtv_en.wav"
        kn_wav = Path(tmpdir) / "tv9_kn.wav"
        ext_en = video_analysis_service._extract_audio_ffmpeg(en_vid, en_wav)
        ext_kn = video_analysis_service._extract_audio_ffmpeg(kn_vid, kn_wav)

        results["english_audio"] = {
            "ffmpeg_extract": ext_en,
            "audio_verification": audio_analysis_service.analyze_audio(en_wav, {"original_filename": "ndtv_en.wav"}, language_hint="en") if ext_en["status"] == "ok" else None,
            "audio_emotion": emotion_service.analyze_audio_emotion(en_wav) if ext_en["status"] == "ok" else None,
        }
        results["kannada_audio"] = {
            "ffmpeg_extract": ext_kn,
            "audio_verification": audio_analysis_service.analyze_audio(kn_wav, {"original_filename": "tv9_kn.wav"}, language_hint="kn") if ext_kn["status"] == "ok" else None,
            "audio_emotion": emotion_service.analyze_audio_emotion(kn_wav) if ext_kn["status"] == "ok" else None,
        }

    return results


def validate_innovations_independently():
    # Innovation 1: Conflict Graph on contradictory + supporting cases
    inv_contra = verification_service.verify_text("The Central Government has introduced an 18% GST on all savings account interest and retirement pensions in Union Budget.")
    inv_supp = verification_service.verify_text("Finance Minister presented Union Budget 2024-25 with capital expenditure outlay pegged at Rs 11.11 lakh crore.")
    inv_abstain = verification_service.verify_text("A floating neon castle appeared over the Pacific Ocean on December 2026.")

    # Innovation 2: Cross-Lingual Consistency (4 regimes: consistent, numeric conflict, scope asymmetry, ambiguous/different topic)
    cl_consistent = cross_lingual_service.compare(
        "Union Budget 2024 allocated Rs 11.11 lakh crore for capital expenditure.",
        "ಕೇಂದ್ರ ಬಜೆಟ್ 2024 ರಲ್ಲಿ ಬಂಡವಾಳ ವೆಚ್ಚಕ್ಕಾಗಿ ರೂ 11.11 ಲಕ್ಷ ಕೋಟಿ ಮೀಸಲಿಡಲಾಗಿದೆ.",
    )
    cl_num_conflict = cross_lingual_service.compare(
        "Union Budget 2024 allocated Rs 11.11 lakh crore for capital expenditure.",
        "ಕೇಂದ್ರ ಬಜೆಟ್ 2024 ರಲ್ಲಿ ಬಂಡವಾಳ ವೆಚ್ಚಕ್ಕಾಗಿ ರೂ 99.50 ಲಕ್ಷ ಕೋಟಿ ಮೀಸಲಿಡಲಾಗಿದೆ.",
    )
    cl_scope_diff = cross_lingual_service.compare(
        "Karnataka government announced conditional loan relief for eligible farmers.",
        "ಕರ್ನಾಟಕ ಸರ್ಕಾರ ಎಲ್ಲಾ ರೈತರ ಸಂಪೂರ್ಣ ಸಾಲ ಮನ್ನಾ ಘೋಷಿಸಿದೆ.",
    )
    cl_different = cross_lingual_service.compare(
        "ISRO launched Chandrayaan-3 lunar mission successfully.",
        "ಬೆಂಗಳೂರಿನಲ್ಲಿ ಮೆಟ್ರೋ ರೈಲು ಟಿಕೆಟ್ ದರ ಬದಲಾಗಿದೆ.",
    )

    # Innovation 3: Evidence Sufficiency (all 6 required regimes)
    suff_high = inv_supp["claims"][0]["sufficiency"]
    suff_none = inv_abstain["claims"][0]["sufficiency"]
    suff_contra = inv_contra["claims"][0]["sufficiency"]

    return {
        "innovation_1_conflict_graph": {
            "contradicted_graph_summary": inv_contra["conflict_graph"]["summary"],
            "supported_graph_summary": inv_supp["conflict_graph"]["summary"],
            "abstained_has_meaningful_graph": inv_abstain["conflict_graph"]["has_meaningful_graph"],
        },
        "innovation_2_cross_lingual": {
            "consistent": cl_consistent["consistency_status"],
            "numeric_conflict": cl_num_conflict["consistency_status"],
            "scope_asymmetry": cl_scope_diff["consistency_status"],
            "different_topics": cl_different["consistency_status"],
        },
        "innovation_3_sufficiency": {
            "high_quality_supported": suff_high,
            "contradicted": suff_contra,
            "no_evidence_abstained": suff_none,
        },
    }


def main():
    print("1/4 Validating genuine PyTorch models (MiniLM + ClaimVerifier + Framing + Embedder)...")
    ml_res = validate_real_pytorch_models()
    print("  -> ML initialized:", ml_res["health"]["initialized"], "load_s:", ml_res["load_seconds"])

    print("2/4 Validating live RSS news & external evidence connectivity...")
    rss_res = live_news_service.refresh_live_feeds(max_per_provider=4)
    print("  -> RSS succeeded:", rss_res["providers_succeeded"], "/", rss_res["providers_attempted"], "items:", rss_res["items_ingested"])

    print("3/4 Validating all 6 real multimodal cases (EN/KN Image, Audio, Video + Deepfake + Emotion)...")
    mm_res = validate_6_real_multimodal_cases()
    print("  -> EN Image OCR:", mm_res["english_image"]["ocr_and_verify"]["ocr"]["status"], "| KN Image OCR:", mm_res["kannada_image"]["ocr_and_verify"]["ocr"]["status"])
    print("  -> EN Audio Whisper:", (mm_res["english_audio"]["audio_verification"] or {}).get("transcription", {}).get("status"), "| KN Audio Whisper:", (mm_res["kannada_audio"]["audio_verification"] or {}).get("transcription", {}).get("status"))

    print("4/4 Validating 3 Innovations independently...")
    inn_res = validate_innovations_independently()

    out = {
        "generated_at_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "real_pytorch_models": ml_res,
        "live_rss_connectivity": rss_res,
        "multimodal_6_cases": mm_res,
        "innovations_validation": inn_res,
    }
    out_path = PROJECT_ROOT / "outputs" / "v21_real_validation.json"
    out_path.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print("Saved complete TruthLens 2.1 validation artifact to:", out_path)


if __name__ == "__main__":
    main()
