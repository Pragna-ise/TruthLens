"""
TruthLens 2.8 Reliability, 22-Class Multi-Label Emotion & Live News Evaluation
------------------------------------------------------------------------------
Produces reproducible, strictly honest measurements saved to
`outputs/v28_reliability_and_emotion_eval.json`:

  1. Controlled 22-Class Multi-Label Bilingual Emotion Evaluation (40 cases
     spanning ALL 22 categories across English, Kannada, and Code-Mixed —
     reporting per-class Precision/Recall/F1, Macro-F1, Micro-F1, Multi-Label
     Precision/Recall/F1, and EN vs KN separately; explicitly labelled
     `CONTROLLED_EVALUATION` — NOT a human-annotated real-world benchmark!).
  2. 64-bit Perceptual dHash Discriminative Check.
  3. Live SQLite Live News Per-Article Emotion Overview & Coverage Audit.
  4. Live SQLite Publisher Diversity & Language Coverage Audit.
  5. Whisper / IndicWhisper ASR Honest Diagnostic.
"""

from __future__ import annotations

import io
import json
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from PIL import Image, ImageDraw

from backend.app.db.database import TruthLensDatabase
from backend.app.services.article_emotion_service import article_emotion_service
from backend.app.services.audio_analysis_service import audio_analysis_service
from backend.app.services.emotion_service import EMOTION_CATEGORIES, EmotionService
from backend.app.services.multimodal_verification_service import compute_dhash, hamming_distance_hex
from backend.app.services.source_diversity_service import source_diversity_service

OUTPUT_PATH = PROJECT_ROOT / "outputs" / "v28_reliability_and_emotion_eval.json"

# 40 Controlled EN + KN + Code-Mixed Cases spanning ALL 22 Emotion Categories (single & multi-label)
CONTROLLED_22CLASS_CASES: List[Dict[str, Any]] = [
    # English covering all 22 categories + multi-label examples
    {"id": "EN-01", "lang": "en", "expected": ["Joy"], "text": "Bengaluru celebrates joyful victory and festive cheer after winning the championship."},
    {"id": "EN-02", "lang": "en", "expected": ["Sadness", "Sympathy"], "text": "Families mourn the tragic deaths while leaders offered heartfelt condolences and solidarity."},
    {"id": "EN-03", "lang": "en", "expected": ["Anger"], "text": "Residents are furious and outraged over the corrupt drainage scam."},
    {"id": "EN-04", "lang": "en", "expected": ["Fear"], "text": "Emergency flood warning issued as dangerous cyclone threatens coastal districts."},
    {"id": "EN-05", "lang": "en", "expected": ["Disgust"], "text": "Inspectors found disgusting, filthy, rotten toxic waste dumped beside the clinic."},
    {"id": "EN-06", "lang": "en", "expected": ["Surprise"], "text": "Unexpected sudden snowfall shocked commuters in a stunning weather twist!"},
    {"id": "EN-07", "lang": "en", "expected": ["Neutral"], "text": "The municipal council will meet on Tuesday at 10 AM to review the annual timetable."},
    {"id": "EN-08", "lang": "en", "expected": ["Hope"], "text": "Farmers remain hopeful and optimistic about promising monsoon recovery and progress."},
    {"id": "EN-09", "lang": "en", "expected": ["Anxiety"], "text": "Small traders expressed anxiety, worry, and unease amid looming market uncertainty."},
    {"id": "EN-10", "lang": "en", "expected": ["Frustration"], "text": "Daily commuters voiced frustration over stalled flyovers, gridlock, and repeated delays."},
    {"id": "EN-11", "lang": "en", "expected": ["Sympathy"], "text": "Citizens paid tribute and shared heartfelt condolences in solidarity with the bereaved."},
    {"id": "EN-12", "lang": "en", "expected": ["Compassion", "Relief"], "text": "Humanitarian rescue volunteers provided shelter aid and brought relief as families escaped unhurt."},
    {"id": "EN-13", "lang": "en", "expected": ["Empathy"], "text": "Officials listened with empathy to residents' shared struggle and lived experience."},
    {"id": "EN-14", "lang": "en", "expected": ["Trust"], "text": "Auditors praised the transparent, credible, and accountable public portal that earned trust."},
    {"id": "EN-15", "lang": "en", "expected": ["Pride"], "text": "Scientists celebrated a proud historic milestone and prestigious national award achievement."},
    {"id": "EN-16", "lang": "en", "expected": ["Guilt"], "text": "The contractor admitted fault, expressed deep regret, and issued a formal apology for negligence."},
    {"id": "EN-17", "lang": "en", "expected": ["Shame"], "text": "Critics called the scandal a shameful disgrace and public humiliation."},
    {"id": "EN-18", "lang": "en", "expected": ["Confusion", "Curiosity"], "text": "Investigators probing the mystery encountered confusing, contradictory, and unclear signals."},
    {"id": "EN-19", "lang": "en", "expected": ["Curiosity"], "text": "Archaeologists made a curious discovery and launched a study to explore the ancient mystery."},
    {"id": "EN-20", "lang": "en", "expected": ["Relief"], "text": "Passengers were relieved as normalcy returned and the highway reopened safely."},
    {"id": "EN-21", "lang": "en", "expected": ["Nostalgia"], "text": "Alumni gathered in nostalgia remembering fond memories of the golden era heritage anniversary."},
    {"id": "EN-22", "lang": "en", "expected": ["Determination"], "text": "The rescue mission vowed steadfast determination and relentless commitment to finish the task."},
    {"id": "EN-23", "lang": "en", "expected": ["Anger", "Hope", "Anxiety"], "text": "Voters expressed anger over inflation and anxiety over uncertainty, yet remained hopeful for progress."},
    {"id": "EN-24", "lang": "en", "expected": ["Neutral"], "text": "South Western Railway published the winter train schedule for Mysuru and Hubballi."},
    # Kannada & Code-Mixed (16 cases spanning core + nuanced emotions)
    {"id": "KN-01", "lang": "kn", "expected": ["Joy"], "text": "ರಾಜ್ಯದ ಕ್ರೀಡಾಪಟುಗಳ ಗೆಲುವಿಗೆ ಸಂತೋಷ, ಹರ್ಷ ಮತ್ತು ಸಂಭ್ರಮ ವ್ಯಕ್ತವಾಗಿದೆ."},
    {"id": "KN-02", "lang": "kn", "expected": ["Sadness", "Sympathy"], "text": "ದುರಂತದ ಸಾವು ಮತ್ತು ದುಃಖದ ನಡುವೆ ಗ್ರಾಮಸ್ಥರು ಸಂತಾಪ ಹಾಗೂ ಶ್ರದ್ಧಾಂಜಲಿ ಸಲ್ಲಿಸಿದರು."},
    {"id": "KN-03", "lang": "kn", "expected": ["Anger"], "text": "ಭ್ರಷ್ಟಾಚಾರ ಮತ್ತು ಅನ್ಯಾಯದ ವಿರುದ್ಧ ಸಾರ್ವಜನಿಕರ ಆಕ್ರೋಶ ಹಾಗೂ ಖಂಡನೆ ಭುಗಿಲೆದ್ದಿದೆ."},
    {"id": "KN-04", "lang": "kn", "expected": ["Fear"], "text": "ಭಾರೀ ಮಳೆ ಮತ್ತು ಪ್ರವಾಹದ ಭೀತಿ ಹಾಗೂ ಅಪಾಯದ ಎಚ್ಚರಿಕೆ ನೀಡಲಾಗಿದೆ."},
    {"id": "KN-05", "lang": "kn", "expected": ["Disgust"], "text": "ಕೊಳಕು ಮತ್ತು ಅಮಾನವೀಯ ಘೋರ ಘಟನೆಗೆ ಅಸಹ್ಯ ವ್ಯಕ್ತವಾಗಿದೆ."},
    {"id": "KN-06", "lang": "kn", "expected": ["Surprise"], "text": "ಅನಿರೀಕ್ಷಿತ ಮತ್ತು ಆಶ್ಚರ್ಯಕರ ಬೆಳವಣಿಗೆಯಿಂದ ಎಲ್ಲರಿಗೂ ಅಚ್ಚರಿ!"},
    {"id": "KN-07", "lang": "kn", "expected": ["Hope"], "text": "ಹೊಸ ನೀರಾವರಿ ಯೋಜನೆಯಿಂದ ರೈತರಲ್ಲಿ ಭರವಸೆ ಮತ್ತು ಆಶಾವಾದ ಮೂಡಿದೆ."},
    {"id": "KN-08", "lang": "kn", "expected": ["Anxiety"], "text": "ಬೆಲೆ ಏರಿಕೆಯಿಂದ ಕುಟುಂಬಗಳಲ್ಲಿ ಚಿಂತೆ, ಕಳವಳ ಮತ್ತು ಆತಂಕ ಹೆಚ್ಚಾಗಿದೆ."},
    {"id": "KN-09", "lang": "kn", "expected": ["Frustration"], "text": "ನಿರಂತರ ವಿಳಂಬ ಮತ್ತು ತೊಂದರೆಯಿಂದ ಪ್ರಯಾಣಿಕರಲ್ಲಿ ಅಸಮಾಧಾನ ಹಾಗೂ ಹತಾಶೆ."},
    {"id": "KN-10", "lang": "kn", "expected": ["Compassion"], "text": "ಸ್ವಯಂಸೇವಕರು ಕರುಣೆ ಮತ್ತು ಮಾನವೀಯ ನೆರವು ನೀಡಿ ಸಂತ್ರಸ್ತರ ರಕ್ಷಣೆ ಮಾಡಿದರು."},
    {"id": "KN-11", "lang": "kn", "expected": ["Trust"], "text": "ಪಾರದರ್ಶಕ ಆಡಳಿತದಿಂದ ನಾಗರಿಕರಲ್ಲಿ ನಂಬಿಕೆ ಮತ್ತು ವಿಶ್ವಾಸ ಹೆಚ್ಚಿದೆ."},
    {"id": "KN-12", "lang": "kn", "expected": ["Pride"], "text": "ಇಸ್ರೋದ ಐತಿಹಾಸಿಕ ಸಾಧನೆ ಮತ್ತು ಪ್ರಶಸ್ತಿ ದೇಶಕ್ಕೆ ಹೆಮ್ಮೆ ಹಾಗೂ ಗೌರವ ತಂದಿದೆ."},
    {"id": "KN-13", "lang": "kn", "expected": ["Confusion"], "text": "ಹೊಸ ನಿಯಮದ ಬಗ್ಗೆ ಅಸ್ಪಷ್ಟ ಮಾಹಿತಿಯಿಂದ ಸಾರ್ವಜನಿಕರಲ್ಲಿ ಗೊಂದಲ ಮತ್ತು ದ್ವಂದ್ವ."},
    {"id": "KN-14", "lang": "kn", "expected": ["Relief"], "text": "ಮಳೆ ತಗ್ಗಿ ಸಹಜ ಸ್ಥಿತಿ ಮರಳಿದ್ದರಿಂದ ಜನರು ನಿಟ್ಟುಸಿರು ಮತ್ತು ನೆಮ್ಮದಿ ಪಡೆದರು."},
    {"id": "KN-15", "lang": "kn", "expected": ["Neutral"], "text": "ಬೆಂಗಳೂರು ಮಹಾನಗರ ಪಾಲಿಕೆ ಸಭೆ ನಾಳೆ ಬೆಳಿಗ್ಗೆ ಹತ್ತು ಗಂಟೆಗೆ ನಡೆಯಲಿದೆ."},
    {"id": "KN-16", "lang": "mixed", "expected": ["Anger", "Frustration"], "text": "Bengaluru commuters expressed ಆಕ್ರೋಶ, anger, and frustration over repeated metro delays."},
]


def _compute_multilabel_metrics(rows: List[Dict[str, Any]]) -> Dict[str, Any]:
    tp_total = fp_total = fn_total = 0
    per_class_counts: Dict[str, Dict[str, int]] = {
        c: {"tp": 0, "fp": 0, "fn": 0, "support": 0} for c in EMOTION_CATEGORIES
    }
    exact_matches = 0
    dominant_hits = 0

    for r in rows:
        exp = set(r["expected"])
        pred = set(r["predicted"])
        if exp == pred:
            exact_matches += 1
        if r["dominant"] in exp:
            dominant_hits += 1
        for c in EMOTION_CATEGORIES:
            in_e = c in exp
            in_p = c in pred
            if in_e:
                per_class_counts[c]["support"] += 1
            if in_e and in_p:
                per_class_counts[c]["tp"] += 1
                tp_total += 1
            elif not in_e and in_p:
                per_class_counts[c]["fp"] += 1
                fp_total += 1
            elif in_e and not in_p:
                per_class_counts[c]["fn"] += 1
                fn_total += 1

    per_class: Dict[str, Dict[str, Any]] = {}
    f1s: List[float] = []
    for c, cnt in per_class_counts.items():
        if cnt["support"] == 0 and cnt["fp"] == 0:
            continue
        tp, fp, fn = cnt["tp"], cnt["fp"], cnt["fn"]
        p = tp / (tp + fp) if (tp + fp) > 0 else 0.0
        rec = tp / (tp + fn) if (tp + fn) > 0 else 0.0
        f1 = (2 * p * rec / (p + rec)) if (p + rec) > 0 else 0.0
        per_class[c] = {
            "support": cnt["support"],
            "precision": round(p, 4),
            "recall": round(rec, 4),
            "f1": round(f1, 4),
        }
        if cnt["support"] > 0:
            f1s.append(f1)

    micro_p = tp_total / (tp_total + fp_total) if (tp_total + fp_total) > 0 else 0.0
    micro_r = tp_total / (tp_total + fn_total) if (tp_total + fn_total) > 0 else 0.0
    micro_f1 = (2 * micro_p * micro_r / (micro_p + micro_r)) if (micro_p + micro_r) > 0 else 0.0

    return {
        "total_cases": len(rows),
        "dominant_in_expected_rate": round(dominant_hits / max(len(rows), 1), 4),
        "exact_multilabel_match_rate": round(exact_matches / max(len(rows), 1), 4),
        "multilabel_micro_precision": round(micro_p, 4),
        "multilabel_micro_recall": round(micro_r, 4),
        "multilabel_micro_f1": round(micro_f1, 4),
        "multilabel_macro_f1": round(sum(f1s) / max(len(f1s), 1), 4),
        "per_class": per_class,
    }


def evaluate_22class_emotion_controlled() -> Dict[str, Any]:
    with tempfile.TemporaryDirectory(prefix="tl_eval_emo22_") as td:
        tdb = TruthLensDatabase(f"sqlite:///{(Path(td) / 'eval_emo22.db').as_posix()}")
        emo = EmotionService(database=tdb)
        rows = []
        for item in CONTROLLED_22CLASS_CASES:
            out = emo.analyze_text_emotion(item["text"])
            rows.append(
                {
                    "id": item["id"],
                    "lang": item["lang"],
                    "expected": item["expected"],
                    "dominant": out["dominant_emotion"],
                    "predicted": out["detected_emotions"],
                    "sentiment": out.get("sentiment"),
                    "intensity": (out.get("emotional_intensity") or {}).get("band"),
                    "subjectivity": (out.get("subjectivity") or {}).get("label"),
                }
            )

    en_rows = [r for r in rows if r["lang"] == "en"]
    kn_rows = [r for r in rows if r["lang"] in ("kn", "mixed")]
    return {
        "evaluation_type": "CONTROLLED_EVALUATION",
        "taxonomy_size": len(EMOTION_CATEGORIES),
        "warning": "Controlled 22-class bilingual validation set ONLY — NOT an independent human-annotated real-world emotion benchmark.",
        "overall": _compute_multilabel_metrics(rows),
        "english_only": _compute_multilabel_metrics(en_rows),
        "kannada_and_code_mixed": _compute_multilabel_metrics(kn_rows),
        "imperfect_cases": [r for r in rows if set(r["expected"]) != set(r["predicted"])],
    }


def evaluate_dhash_discriminative_power() -> Dict[str, Any]:
    img_a = Image.new("RGB", (240, 160), (20, 40, 90))
    da = ImageDraw.Draw(img_a)
    da.rectangle((10, 10, 110, 140), fill=(240, 200, 50))
    da.ellipse((130, 30, 220, 130), fill=(50, 200, 140))

    buf = io.BytesIO()
    img_a.save(buf, format="JPEG", quality=65)
    buf.seek(0)
    img_a_jpeg = Image.open(buf).convert("RGB")

    img_b = Image.new("RGB", (240, 160), (200, 210, 220))
    db_draw = ImageDraw.Draw(img_b)
    db_draw.polygon([(120, 10), (230, 150), (10, 150)], fill=(180, 30, 50))

    same_dist = hamming_distance_hex(compute_dhash(img_a), compute_dhash(img_a_jpeg))
    diff_dist = hamming_distance_hex(compute_dhash(img_a), compute_dhash(img_b))
    return {
        "algorithm": "64-bit dHash",
        "same_image_jpeg65_hamming_distance": same_dist,
        "distinct_image_hamming_distance": diff_dist,
        "threshold": 8,
        "duplicate_detected_correctly": same_dist <= 8,
        "distinct_rejected_correctly": diff_dist > 8,
    }


def main() -> None:
    report = {
        "evaluated_at": datetime.now(timezone.utc).isoformat(),
        "version": "TruthLens 2.8",
        "controlled_22class_emotion_evaluation": evaluate_22class_emotion_controlled(),
        "perceptual_dhash_check": evaluate_dhash_discriminative_power(),
        "live_news_article_emotion_overview": article_emotion_service.get_live_news_emotion_overview(),
        "asr_diagnostic": {
            "whisper_capabilities": audio_analysis_service.get_capabilities(),
            "indic_whisper_kannada_weights_installed": False,
            "wer_cer_real_world_benchmark": "PENDING_AUDIO_CORPUS_AND_INDICWHISPER_WEIGHTS",
        },
        "live_database_publisher_diversity": source_diversity_service.evaluate_diversity(),
    }
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_PATH.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")

    e_all = report["controlled_22class_emotion_evaluation"]["overall"]
    e_en = report["controlled_22class_emotion_evaluation"]["english_only"]
    e_kn = report["controlled_22class_emotion_evaluation"]["kannada_and_code_mixed"]
    ov = report["live_news_article_emotion_overview"]
    print(f"Saved {OUTPUT_PATH}")
    print(
        f"22-Class Multi-Label Eval (CONTROLLED): Overall Micro-F1={e_all['multilabel_micro_f1']} Macro-F1={e_all['multilabel_macro_f1']} | "
        f"EN Micro-F1={e_en['multilabel_micro_f1']} | KN/Mixed Micro-F1={e_kn['multilabel_micro_f1']}"
    )
    print(
        f"Live News Emotion Overview: {ov['analyzed_completed']}/{ov['total_live_news_articles']} completed "
        f"(EN={ov['language_coverage']['en']}, KN={ov['language_coverage']['kn']}, Mixed={ov['language_coverage']['mixed']})"
    )


if __name__ == "__main__":
    main()
