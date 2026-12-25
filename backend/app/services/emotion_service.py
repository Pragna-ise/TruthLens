"""
TruthLens 2.8 Expanded 22-Class Multi-Label Multilingual Emotion Intelligence Service
-------------------------------------------------------------------------------------
Supports the complete 22-category multilingual emotion taxonomy with multi-label
classification and 4 strictly separated emotional dimensions:

  1. Sentiment: positive / negative / mixed / neutral (NOT equated with Joy/Sadness)
  2. Emotion (22 categories, multi-label):
       Joy, Sadness, Anger, Fear, Disgust, Surprise, Neutral,
       Hope, Anxiety, Frustration, Sympathy, Compassion, Empathy,
       Trust, Pride, Guilt, Shame, Confusion, Curiosity, Relief,
       Nostalgia, Determination
  3. Emotional Intensity: Low / Moderate / High (NOT equated with factual severity)
  4. Subjectivity: factual_oriented / mixed / opinion_oriented

CRITICAL INTEGRITY & MODALITY SAFEGUARDS:
- Strictly separates modalities: `textual_emotion`, `vocal_emotion`, `facial_expression_estimate`.
- NEVER generates truth verdicts or equates emotionally charged language with misinformation.
- NEVER silently substitutes Neutral when a modality is missing, failed, or lacks text.
- Vocal prosody supports ONLY acoustic arousal/valence cues (6 categories); cognitive/social
  emotions (e.g., Guilt, Shame, Nostalgia, Trust, Curiosity) are explicitly marked text-only.
- Facial-expression landmarks report observable facial geometry ONLY and NEVER infer
  internal psychological states or map facial pixels onto the 22 internal emotion classes.
- Provides separate Headline vs. Article-Body analysis for Live News articles.
"""

from __future__ import annotations

import json
import logging
import re
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import cv2
import numpy as np

from ..core.config import settings
from ..db.database import TruthLensDatabase, db
from .multilingual_service import multilingual_service

logger = logging.getLogger("truthlens.emotion")

MODEL_NAME = "truthlens-multilabel-bilingual-emotion"
MODEL_VERSION = "2.8.0-lexicon-22class"

EMOTION_CATEGORIES: List[str] = [
    "Joy",
    "Sadness",
    "Anger",
    "Fear",
    "Disgust",
    "Surprise",
    "Neutral",
    "Hope",
    "Anxiety",
    "Frustration",
    "Sympathy",
    "Compassion",
    "Empathy",
    "Trust",
    "Pride",
    "Guilt",
    "Shame",
    "Confusion",
    "Curiosity",
    "Relief",
    "Nostalgia",
    "Determination",
]

VOCAL_SUPPORTED_CATEGORIES: List[str] = ["Anger", "Fear", "Surprise", "Sadness", "Joy", "Neutral"]

EMOTION_TAXONOMY_META: Dict[str, Dict[str, Any]] = {
    "Joy": {"color": "#10b981", "polarity": "positive", "vocal_supported": True, "facial_supported": False},
    "Sadness": {"color": "#3b82f6", "polarity": "negative", "vocal_supported": True, "facial_supported": False},
    "Anger": {"color": "#ef4444", "polarity": "negative", "vocal_supported": True, "facial_supported": False},
    "Fear": {"color": "#f59e0b", "polarity": "negative", "vocal_supported": True, "facial_supported": False},
    "Disgust": {"color": "#ec4899", "polarity": "negative", "vocal_supported": False, "facial_supported": False},
    "Surprise": {"color": "#8b5cf6", "polarity": "ambiguous", "vocal_supported": True, "facial_supported": False},
    "Neutral": {"color": "#64748b", "polarity": "neutral", "vocal_supported": True, "facial_supported": False},
    "Hope": {"color": "#22c55e", "polarity": "positive", "vocal_supported": False, "facial_supported": False},
    "Anxiety": {"color": "#fb923c", "polarity": "negative", "vocal_supported": False, "facial_supported": False},
    "Frustration": {"color": "#f97316", "polarity": "negative", "vocal_supported": False, "facial_supported": False},
    "Sympathy": {"color": "#38bdf8", "polarity": "prosocial", "vocal_supported": False, "facial_supported": False},
    "Compassion": {"color": "#14b8a6", "polarity": "prosocial", "vocal_supported": False, "facial_supported": False},
    "Empathy": {"color": "#06b6d4", "polarity": "prosocial", "vocal_supported": False, "facial_supported": False},
    "Trust": {"color": "#0ea5e9", "polarity": "positive", "vocal_supported": False, "facial_supported": False},
    "Pride": {"color": "#eab308", "polarity": "positive", "vocal_supported": False, "facial_supported": False},
    "Guilt": {"color": "#a855f7", "polarity": "negative", "vocal_supported": False, "facial_supported": False},
    "Shame": {"color": "#d946ef", "polarity": "negative", "vocal_supported": False, "facial_supported": False},
    "Confusion": {"color": "#94a3b8", "polarity": "cognitive", "vocal_supported": False, "facial_supported": False},
    "Curiosity": {"color": "#6366f1", "polarity": "cognitive", "vocal_supported": False, "facial_supported": False},
    "Relief": {"color": "#34d399", "polarity": "positive", "vocal_supported": False, "facial_supported": False},
    "Nostalgia": {"color": "#c084fc", "polarity": "ambiguous", "vocal_supported": False, "facial_supported": False},
    "Determination": {"color": "#2563eb", "polarity": "positive", "vocal_supported": False, "facial_supported": False},
}

# Bilingual English + Kannada (ಕನ್ನಡ) multi-label cue lexicon for all 21 non-neutral categories
BILINGUAL_EMOTION_LEXICON: Dict[str, List[str]] = {
    "Joy": [
        "happy", "joy", "joyful", "celebration", "celebrate", "celebrates", "thrilled", "delight",
        "delighted", "cheered", "cheer", "triumph", "victory", "elated", "jubilant", "festive",
        "congratulations", "rejoice", "win", "won", "winning", "welcomed",
        "ಸಂತೋಷ", "ಸಂತಸ", "ಸಂಭ್ರಮ", "ಹರ್ಷ", "ಖುಷಿ", "ವಿಜಯ", "ಗೆಲುವು", "ಶುಭಾಶಯ", "ಉಲ್ಲಾಸ",
    ],
    "Sadness": [
        "tragedy", "tragic", "mourning", "mourn", "grief", "deaths", "killed", "victims", "loss",
        "devastating", "disaster", "landslide", "heartbreaking", "suffering", "casualties",
        "funeral", "sorrow", "tearful", "bereaved", "died", "fatal", "bleak",
        "ದುಃಖ", "ಶೋಕ", "ಸಾವು", "ಮೃತ", "ದುರಂತ", "ಭೂಕುಸಿತ", "ನಷ್ಟ", "ಕಣ್ಣೀರು", "ನೋವು", "ವಿಷಾದ",
    ],
    "Anger": [
        "outrage", "furious", "angry", "anger", "condemn", "condemned", "attack", "clash", "riot",
        "scam", "betrayal", "corrupt", "corruption", "fury", "rage", "accuse", "blasts", "slams",
        "protest", "protesters", "violence", "reckless", "demands action", "indignation",
        "ಆಕ್ರೋಶ", "ಕೋಪ", "ಖಂಡನೆ", "ಗಲಭೆ", "ಹಿಂಸಾಚಾರ", "ಭ್ರಷ್ಟಾಚಾರ", "ಹಗರಣ", "ಪ್ರತಿಭಟನೆ", "ಧಿಕ್ಕಾರ", "ಅನ್ಯಾಯ",
    ],
    "Fear": [
        "panic", "fear", "terror", "threat", "threatens", "warning", "alert", "danger", "dangerous",
        "emergency", "curfew", "evacuate", "evacuation", "catastrophe", "outbreak", "alarm",
        "deadly", "severe", "flood warning", "collapse", "dread", "terrifying", "cyclone", "quake",
        "ಭಯ", "ಎಚ್ಚರಿಕೆ", "ಅಪಾಯ", "ತುರ್ತು", "ಕರ್ಫ್ಯೂ", "ಪ್ರವಾಹ", "ಭೀತಿ", "ಆತಂಕಕಾರಿ",
    ],
    "Disgust": [
        "repulsive", "disgusting", "appalling", "abhorrent", "filthy", "toxic", "horrific",
        "inhumane", "atrocity", "vile", "despicable", "rotten", "foul", "contaminate", "contaminated",
        "ಅಸಹ್ಯ", "ಘೋರ", "ಅಮಾನವೀಯ", "ನಿಂದನೀಯ", "ಕೊಳಕು",
    ],
    "Surprise": [
        "shocking", "shocked", "unexpected", "sudden", "stunned", "bombshell", "unprecedented",
        "dramatic", "twist", "astonishing", "surprising", "unbelievable", "stunning", "startling",
        "ಆಘಾತಕಾರಿ", "ಅಚ್ಚರಿ", "ದಿಢೀರ್", "ಅನಿರೀಕ್ಷಿತ", "ಆಶ್ಚರ್ಯಕರ", "ಬ್ರೇಕಿಂಗ್",
    ],
    "Hope": [
        "hope", "hopeful", "optimistic", "optimism", "promising", "brighter", "aspire", "aspiration",
        "recovery", "revival", "renewed", "progress", "opportunity", "look forward", "encouraging",
        "ಭರವಸೆ", "ಆಶಾವಾದ", "ನಿರೀಕ್ಷೆ", "ಮುನ್ನಡೆ", "ಚೇತರಿಕೆ",
    ],
    "Anxiety": [
        "anxiety", "anxious", "worried", "worry", "worries", "nervous", "unease", "uneasy",
        "apprehension", "uncertainty", "uncertain", "tense", "tension", "jittery", "stress",
        "stressed", "fears over", "concern", "concerns", "concerned", "looming", "crisis",
        "ಆತಂಕ", "ಚಿಂತೆ", "ಕಳವಳ", "ಉದ್ವಿಗ್ನ", "ಬಿಕ್ಕಟ್ಟು", "ಅನಿಶ್ಚಿತತೆ",
    ],
    "Frustration": [
        "frustration", "frustrated", "frustrating", "exasperated", "fed up", "stalled", "gridlock",
        "bottleneck", "delayed again", "repeated delays", "harassment", "helpless", "stuck",
        "inconvenience", "potholes", "outage", "backlog", "red tape",
        "ಅಸಮಾಧಾನ", "ಹತಾಶೆ", "ಬೇಸರ", "ವಿಳಂಬ", "ತೊಂದರೆ", "ಕಿರಿಕಿರಿ",
    ],
    "Sympathy": [
        "sympathy", "condolences", "condole", "tribute", "solidarity", "thoughts and prayers",
        "stand with", "mourns with", "heartfelt", "commiserate",
        "ಸಂತಾಪ", "ಸಹಾನುಭೂತಿ", "ಶ್ರದ್ಧಾಂಜಲಿ", "ಸಾಂತ್ವನ",
    ],
    "Compassion": [
        "compassion", "compassionate", "humanitarian", "relief camp", "volunteers", "aid",
        "rescue", "rescued", "shelter", "kindness", "generous", "donate", "donation", "care",
        "ಕರುಣೆ", "ಮಾನವೀಯ", "ನೆರವು", "ರಕ್ಷಣೆ", "ಸಹಾಯಹಸ್ತ", "ಸೇವಾ",
    ],
    "Empathy": [
        "empathy", "empathetic", "understand their pain", "shared struggle", "lived experience",
        "listen to residents", "walked in", "felt deeply", "sensitive to",
        "ಸಹವೇದನೆ", "ಅನುಭೂತಿ", "ಸ್ಪಂದನೆ",
    ],
    "Trust": [
        "trust", "trusted", "credible", "transparent", "accountable", "reliable", "confidence in",
        "verified", "assured", "assurance", "reassured", "faith in", "dependable",
        "ನಂಬಿಕೆ", "ವಿಶ್ವಾಸ", "ಪಾರದರ್ಶಕ", "ಭರವಸಾರ್ಹ",
    ],
    "Pride": [
        "pride", "proud", "historic", "milestone", "achievement", "achieved", "breakthrough",
        "honour", "honor", "prestigious", "acclaim", "lauded", "felicitated", "national award",
        "ಹೆಮ್ಮೆ", "ಗೌರವ", "ಐತಿಹಾಸಿಕ", "ಸಾಧನೆ", "ಕೀರ್ತಿ", "ಪ್ರಶಸ್ತಿ",
    ],
    "Guilt": [
        "guilt", "guilty", "apologized", "apologised", "apology", "regret", "regrets", "remorse",
        "admitted fault", "took responsibility", "culpable", "negligence", "blamed themselves",
        "ತಪ್ಪಿತಸ್ಥ", "ಕ್ಷಮೆಯಾಚನೆ", "ಪಶ್ಚಾತ್ತಾಪ", "ಅಪರಾಧಿ",
    ],
    "Shame": [
        "shame", "shameful", "disgrace", "disgraceful", "humiliation", "humiliated", "embarrassment",
        "embarrassing", "scandal", "stigma", "dishonour", "dishonor",
        "ಅವಮಾನ", "ನಾಚಿಕೆಗೇಡು", "ಕಳಂಕ", "ಅಪಮಾನ",
    ],
    "Confusion": [
        "confusion", "confused", "confusing", "unclear", "ambiguous", "contradictory", "baffled",
        "puzzled", "chaos", "mixed signals", "lack of clarity", "perplexed", "disarray",
        "ಗೊಂದಲ", "ಅಸ್ಪಷ್ಟ", "ದ್ವಂದ್ವ", "ತಿಳಿಯದೆ",
    ],
    "Curiosity": [
        "curiosity", "curious", "investigate", "investigation", "probe", "probing", "discovery",
        "discovered", "exploring", "mystery", "mysterious", "questions remain", "study reveals",
        "researchers", "why did", "how did", "archaeologists",
        "ಕುತೂಹಲ", "ತನಿಖೆ", "ಸಂಶೋಧನೆ", "ಪತ್ತೆ", "ರಹಸ್ಯ",
    ],
    "Relief": [
        "relief", "relieved", "rescued safely", "averted", "spared", "reopened", "restored",
        "normalcy returned", "eased", "subsided", "safe return", "escaped unhurt", "cleared",
        "ಪರಿಹಾರ", "ನಿಟ್ಟುಸಿರು", "ಸುರಕ್ಷಿತ", "ನೆಮ್ಮದಿ", "ಸಹಜ ಸ್ಥಿತಿ",
    ],
    "Nostalgia": [
        "nostalgia", "nostalgic", "remembering", "anniversary", "heritage", "decades ago",
        "golden era", "fond memories", "retrospective", "classic", "vintage", "legacy",
        "ನೆನಪು", "ಪರಂಪರೆ", "ಹಳೆಯ ದಿನ", "ಸ್ಮರಣೆ", "ವಾರ್ಷಿಕೋತ್ಸವ",
    ],
    "Determination": [
        "determination", "determined", "resolved", "resolve", "committed", "commitment", "pledge",
        "pledged", "vowed", "vow", "steadfast", "relentless", "perseverance", "will ensure",
        "mission", "push ahead", "crackdown",
        "ದೃಢನಿಶ್ಚಯ", "ಸಂಕಲ್ಪ", "ಬದ್ಧತೆ", "ಛಲ", "ಪಣ",
    ],
}

POSITIVE_SENTIMENT_CATS = {"Joy", "Hope", "Trust", "Pride", "Relief", "Compassion", "Determination"}
NEGATIVE_SENTIMENT_CATS = {"Anger", "Fear", "Sadness", "Disgust", "Anxiety", "Frustration", "Guilt", "Shame"}

SUBJECTIVITY_OPINION_CUES = (
    "believe", "think", "opinion", "editorial", "should", "must", "worst", "best",
    "unacceptable", "shameful", "brilliant", "terrible", "pathetic", "amazing",
    "clearly", "obviously", "allegedly", "claims", "blasts", "slams", "outrageous",
    "ಅಭಿಪ್ರಾಯ", "ಸಂಪಾದಕೀಯ", "ಅತ್ಯುತ್ತಮ", "ಕೆಟ್ಟ", "ನಿಂದನೀಯ",
)
SENSATIONAL_HEADLINE_CUES = (
    "shocking", "bombshell", "blasts", "slams", "chaos", "fury", "explosive",
    "exposed", "unbelievable", "panic", "horror", "meltdown", "warns", "disaster",
    "breaking", "massive outrage", "ಆಘಾತಕಾರಿ", "ಭುಗಿಲೆದ್ದಿದೆ", "ಬ್ರೇಕಿಂಗ್", "ತೀವ್ರ ಆಕ್ರೋಶ",
)

NON_SUPPORTED_SCRIPT_RE = re.compile(r"[\u0400-\u04FF\u0600-\u06FF\u4E00-\u9FFF\u3040-\u30FF\uAC00-\uD7AF]")
LATIN_OR_KANNADA_RE = re.compile(r"[A-Za-z\u0C80-\u0CFF]")


def get_emotion_taxonomy() -> Dict[str, Any]:
    return {
        "model_name": MODEL_NAME,
        "model_version": MODEL_VERSION,
        "classification_type": "multi_label",
        "total_categories": len(EMOTION_CATEGORIES),
        "categories": [
            {"name": cat, **EMOTION_TAXONOMY_META[cat]}
            for cat in EMOTION_CATEGORIES
        ],
        "vocal_supported_categories": VOCAL_SUPPORTED_CATEGORIES,
        "facial_supported_categories": [],
        "separate_dimensions": ["sentiment", "emotion", "emotional_intensity", "subjectivity"],
        "honest_limitations": [
            "Textual 22-class classification uses a transparent bilingual English/Kannada lexicon and sentence progression.",
            "Calibrated neural probabilities across all 22 categories are NOT claimed until validated on a human-annotated bilingual dataset.",
            "Vocal prosody supports only acoustic arousal/valence cues (6 categories) and NEVER reuses text emotion predictions.",
            "Facial landmarks NEVER classify internal emotions or psychological states.",
        ],
    }


def _detect_script_support(text: str) -> Tuple[bool, str]:
    """Return (is_supported, reason_if_unsupported)."""
    lat_kn = len(LATIN_OR_KANNADA_RE.findall(text))
    other = len(NON_SUPPORTED_SCRIPT_RE.findall(text))
    if other > 0 and lat_kn < 4:
        return False, "Text uses a script outside TruthLens's supported English and Kannada languages."
    return True, ""


class EmotionService:
    """Genuine multimodal 22-class multi-label emotion intelligence separating text, audio prosody, and facial estimates."""

    def __init__(self, database: Optional[TruthLensDatabase] = None):
        self.db = database or db
        self.speech_ckpt = settings.MODELS_DIR / "speech_emotion" / "cnn_lstm_model.pth"
        self.yunet_path = settings.MODELS_DIR / "face_detection_yunet_2023mar.onnx"

    def analyze_text_emotion(self, text: str) -> Dict[str, Any]:
        """
        Sentence-level bilingual (EN + KN + Code-Mixed) 22-class multi-label textual emotion analysis.
        Separates Sentiment, Emotion (dominant + secondary), Intensity, and Subjectivity.
        """
        norm = multilingual_service.normalize_text(text)
        lang_info = multilingual_service.detect_language(norm)
        if not norm:
            return {
                "available": False,
                "status": "not_provided",
                "analysis_status": "insufficient_text",
                "modality": "text",
                "language": lang_info,
                "dominant_emotion": "UNAVAILABLE",
                "secondary_emotions": [],
                "detected_emotions": [],
                "distribution": {},
                "segments": [],
                "supporting_excerpts": [],
                "highlighted_cues": [],
                "model_name": MODEL_NAME,
                "model_version": MODEL_VERSION,
                "reason": "Input text was empty; TruthLens never substitutes Neutral for empty input.",
            }

        is_supported, unsupp_reason = _detect_script_support(norm)
        if not is_supported:
            return {
                "available": False,
                "status": "unsupported_language",
                "analysis_status": "unsupported_language",
                "modality": "text",
                "language": {"code": "unsupported", "name": "Unsupported Script"},
                "dominant_emotion": "UNAVAILABLE",
                "secondary_emotions": [],
                "detected_emotions": [],
                "distribution": {},
                "segments": [],
                "supporting_excerpts": [],
                "highlighted_cues": [],
                "model_name": MODEL_NAME,
                "model_version": MODEL_VERSION,
                "reason": unsupp_reason,
            }

        raw_sentences = [s.strip() for s in re.split(r"(?<=[.!?।])\s+|\n+", norm) if s.strip()]
        if not raw_sentences:
            raw_sentences = [norm]

        totals: Dict[str, float] = {c: 0.0 for c in EMOTION_CATEGORIES}
        cat_cue_counts: Dict[str, int] = {c: 0 for c in EMOTION_CATEGORIES}
        segments: List[Dict[str, Any]] = []
        supporting_excerpts: List[Dict[str, Any]] = []
        all_cues: List[Dict[str, Any]] = []

        for idx, sent in enumerate(raw_sentences[:30], start=1):
            lower = sent.lower()
            seg_scores: Dict[str, float] = {c: 0.0 for c in EMOTION_CATEGORIES}
            matched_terms: List[Dict[str, str]] = []

            for cat, terms in BILINGUAL_EMOTION_LEXICON.items():
                for term in terms:
                    is_kn = any("\u0C80" <= ch <= "\u0CFF" for ch in term)
                    found = (term in sent) if is_kn else bool(re.search(r"\b" + re.escape(term) + r"\b", lower))
                    if found:
                        seg_scores[cat] += 1.0
                        cat_cue_counts[cat] += 1
                        matched_terms.append({"term": term, "emotion": cat})
                        all_cues.append({"term": term, "emotion": cat, "sentence_index": idx})

            exclam = sent.count("!")
            if exclam >= 1:
                seg_scores["Surprise"] += 0.35 * min(exclam, 3)

            non_neutral_sum = sum(v for k, v in seg_scores.items() if k != "Neutral")
            if non_neutral_sum == 0.0:
                seg_scores["Neutral"] = 1.0
                seg_dom = "Neutral"
                seg_sec: List[str] = []
            else:
                seg_scores["Neutral"] = 0.25
                ranked_seg = sorted(
                    ((k, v) for k, v in seg_scores.items() if k != "Neutral" and v > 0),
                    key=lambda kv: (-kv[1], kv[0]),
                )
                seg_dom = ranked_seg[0][0]
                seg_sec = [k for k, v in ranked_seg[1:4] if v >= 0.7]

            seg_total = sum(seg_scores.values())
            seg_dist = {k: round(v / max(seg_total, 1e-6), 3) for k, v in seg_scores.items() if v > 0}
            for k in EMOTION_CATEGORIES:
                totals[k] += seg_scores[k]

            segments.append(
                {
                    "segment_index": idx,
                    "text": sent,
                    "dominant_emotion": seg_dom,
                    "secondary_emotions": seg_sec,
                    "matched_cues": matched_terms,
                    "distribution": seg_dist,
                }
            )
            if matched_terms:
                supporting_excerpts.append(
                    {
                        "sentence_index": idx,
                        "excerpt": sent[:320],
                        "emotions": sorted({m["emotion"] for m in matched_terms}),
                        "matched_terms": [m["term"] for m in matched_terms[:8]],
                    }
                )

        grand = sum(totals.values())
        dist = {k: round(v / max(grand, 1e-6), 3) for k, v in totals.items()}
        ranked_non_neutral = sorted(
            ((k, dist[k], cat_cue_counts[k]) for k in EMOTION_CATEGORIES if k != "Neutral" and dist[k] > 0),
            key=lambda item: (-item[1], -item[2], item[0]),
        )

        if ranked_non_neutral and (ranked_non_neutral[0][1] >= 0.14 or ranked_non_neutral[0][2] >= 1):
            dominant = ranked_non_neutral[0][0]
            secondary = [
                k for k, sc, cnt in ranked_non_neutral[1:5]
                if (sc >= 0.10 or cnt >= 1)
            ]
            detected_emotions = [dominant] + secondary
        else:
            dominant = "Neutral"
            secondary = []
            detected_emotions = ["Neutral"]

        # Dimension 1: Sentiment (strictly distinct from Joy/Sadness!)
        pos_mass = sum(dist.get(c, 0.0) for c in POSITIVE_SENTIMENT_CATS)
        neg_mass = sum(dist.get(c, 0.0) for c in NEGATIVE_SENTIMENT_CATS)
        if pos_mass >= 0.18 and neg_mass >= 0.18:
            sentiment_label = "mixed"
        elif pos_mass >= 0.16 and pos_mass > neg_mass:
            sentiment_label = "positive"
        elif neg_mass >= 0.16 and neg_mass > pos_mass:
            sentiment_label = "negative"
        else:
            sentiment_label = "neutral"

        # Dimension 3: Emotional Intensity (separate from emotion class & factual severity!)
        intensity_score = round(max(0.0, min(1.0, 1.0 - dist.get("Neutral", 1.0))), 3)
        intensity_band = "High" if intensity_score >= 0.65 else ("Moderate" if intensity_score >= 0.30 else "Low")

        # Dimension 4: Subjectivity (factual-oriented vs opinion-oriented language)
        norm_low = norm.lower()
        subj_hits = [
            w for w in SUBJECTIVITY_OPINION_CUES
            if (w in norm if any("\u0C80" <= ch <= "\u0CFF" for ch in w) else bool(re.search(r"\b" + re.escape(w) + r"\b", norm_low)))
        ]
        exclam_total = norm.count("!")
        subj_score = round(min(1.0, (len(subj_hits) * 0.22) + (min(exclam_total, 3) * 0.12) + (intensity_score * 0.25)), 3)
        if subj_score >= 0.52:
            subj_label = "opinion_oriented"
        elif subj_score >= 0.24:
            subj_label = "mixed"
        else:
            subj_label = "factual_oriented"

        uncertainty_notes: List[str] = []
        if len(all_cues) == 0:
            uncertainty_notes.append(
                "No explicit 22-class emotion lexicon cues matched; language may be neutral, factual, or convey implicit tone."
            )
        if lang_info.get("code") == "mixed":
            uncertainty_notes.append("Code-mixed English/Kannada text detected; cross-script idioms and sarcasm can introduce ambiguity.")
        if any(neg_w in norm_low for neg_w in ("not ", "never ", "no ", "isn't ", "don't ", "ಅಲ್ಲ", "ಇಲ್ಲ")):
            uncertainty_notes.append("Negation markers detected; lexicon-based scoring may not invert negated emotional expressions.")

        return {
            "available": True,
            "status": "ok",
            "analysis_status": "completed",
            "modality": "text",
            "classification_type": "multi_label",
            "language": lang_info,
            "dominant_emotion": dominant,
            "secondary_emotions": secondary,
            "detected_emotions": detected_emotions,
            "sentiment": sentiment_label,
            "emotional_intensity": {
                "score": intensity_score,
                "band": intensity_band,
                "cue_count": len(all_cues),
                "note": "Estimates strength of expressed emotional wording; does NOT equate to factual severity or credibility.",
            },
            "subjectivity": {
                "label": subj_label,
                "score": subj_score,
                "cues": subj_hits[:10],
            },
            "dimensions": {
                "sentiment": sentiment_label,
                "emotion": {"dominant": dominant, "secondary": secondary, "detected": detected_emotions},
                "emotional_intensity": {"band": intensity_band, "score": intensity_score},
                "subjectivity": {"label": subj_label, "score": subj_score},
            },
            "distribution": dist,
            "active_distribution": {k: v for k, v in dist.items() if v > 0},
            "segments": segments,
            "sentence_progression": {
                "order_basis": "article_sentence_sequence",
                "is_time_based_media_timeline": False,
                "sentences": [
                    {
                        "sentence_index": s["segment_index"],
                        "dominant_emotion": s["dominant_emotion"],
                        "secondary_emotions": s["secondary_emotions"],
                        "excerpt": s["text"][:180],
                    }
                    for s in segments
                ],
            },
            "supporting_excerpts": supporting_excerpts[:10],
            "highlighted_cues": all_cues[:40],
            "uncertainty_notes": uncertainty_notes,
            "calibrated_probabilities_available": False,
            "model_name": MODEL_NAME,
            "model_version": MODEL_VERSION,
            "model_used": f"{MODEL_NAME} ({MODEL_VERSION})",
            "analyzed_at": datetime.now(timezone.utc).isoformat(),
            "disclaimer": (
                "Textual emotion reflects observable emotional wording across 22 categories; "
                "it does NOT establish factual accuracy, bias, or misinformation."
            ),
        }

    def analyze_article_emotion(
        self,
        title: str,
        body: str,
        language_hint: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Dedicated Live News per-article emotion analysis:
          - Analyzes Headline and Article Body SEPARATELY.
          - Detects headline-vs-body tone differences & emotionally intensified wording.
          - Returns honest `insufficient_text` or `unsupported_language` when applicable
            (NEVER fabricates Neutral when text is missing or unsupported!).
        """
        clean_title = multilingual_service.normalize_text(title or "")
        clean_body = multilingual_service.normalize_text(body or "")
        combined = f"{clean_title}. {clean_body}".strip(" .")
        analyzed_at = datetime.now(timezone.utc).isoformat()

        is_supported, unsupp_reason = _detect_script_support(combined)
        if combined and not is_supported:
            return {
                "analysis_status": "unsupported_language",
                "language": {"code": "unsupported", "name": "Unsupported Script"},
                "model_name": MODEL_NAME,
                "model_version": MODEL_VERSION,
                "dominant_emotion": None,
                "secondary_emotions": [],
                "detected_emotions": [],
                "sentiment": None,
                "intensity_band": None,
                "subjectivity_label": None,
                "headline_emotion": None,
                "body_emotion": None,
                "headline_body_comparison": None,
                "distribution": {},
                "supporting_excerpts": [],
                "sentence_progression": None,
                "limitations": [unsupp_reason],
                "error_message": unsupp_reason,
                "analyzed_at": analyzed_at,
            }

        tokens = [t for t in re.split(r"\s+", combined) if len(t) >= 2]
        if len(combined) < 15 or len(tokens) < 3:
            return {
                "analysis_status": "insufficient_text",
                "language": multilingual_service.detect_language(combined) if combined else {"code": "unknown", "name": "Unknown"},
                "model_name": MODEL_NAME,
                "model_version": MODEL_VERSION,
                "dominant_emotion": None,
                "secondary_emotions": [],
                "detected_emotions": [],
                "sentiment": None,
                "intensity_band": None,
                "subjectivity_label": None,
                "headline_emotion": None,
                "body_emotion": None,
                "headline_body_comparison": None,
                "distribution": {},
                "supporting_excerpts": [],
                "sentence_progression": None,
                "limitations": [
                    "Insufficient article text available for reliable textual emotion analysis; TruthLens abstains rather than fabricating Neutral."
                ],
                "error_message": "Article has fewer than 3 tokens / 15 characters.",
                "analyzed_at": analyzed_at,
            }

        overall = self.analyze_text_emotion(combined)
        headline_res = self.analyze_text_emotion(clean_title) if len(clean_title) >= 6 else None
        body_res = self.analyze_text_emotion(clean_body) if len(clean_body) >= 12 else None

        # Headline vs Body Comparison
        h_tone = headline_res["dominant_emotion"] if (headline_res and headline_res.get("available")) else None
        b_tone = body_res["dominant_emotion"] if (body_res and body_res.get("available")) else None
        h_int = (headline_res.get("emotional_intensity") or {}).get("score", 0.0) if headline_res else 0.0
        b_int = (body_res.get("emotional_intensity") or {}).get("score", 0.0) if body_res else 0.0
        h_band = (headline_res.get("emotional_intensity") or {}).get("band") if headline_res else None
        b_band = (body_res.get("emotional_intensity") or {}).get("band") if body_res else None

        low_title = clean_title.lower()
        sensational_hits = [
            c for c in SENSATIONAL_HEADLINE_CUES
            if (c in clean_title if any("\u0C80" <= ch <= "\u0CFF" for ch in c) else bool(re.search(r"\b" + re.escape(c) + r"\b", low_title)))
        ]
        all_caps_words = [w for w in re.findall(r"\b[A-Z]{4,}\b", clean_title) if w not in {"INDIA", "BMRCL", "ISRO", "NASA", "COVID", "BJP", "NDA", "UPA", "NDTV", "BBC", "PTI", "IANS", "RBI", "SEBI", "GST", "UPI", "AIIMS", "WHO", "UNSC"}]
        if all_caps_words:
            sensational_hits.extend([f"ALL-CAPS:{w}" for w in all_caps_words[:3]])
        if "!" in clean_title:
            sensational_hits.append("exclamation_punctuation")

        tone_differs = bool(h_tone and b_tone and h_tone != b_tone)
        headline_more_intense = bool(headline_res and body_res and (h_int - b_int) >= 0.25)

        if h_tone and b_tone:
            if tone_differs:
                diff_summary = (
                    f"Headline reflects {h_tone} ({h_band} intensity) while article body reflects "
                    f"{b_tone} ({b_band} intensity)."
                )
            elif headline_more_intense:
                diff_summary = (
                    f"Both headline and body reflect {h_tone}, though the headline uses noticeably stronger emotional wording "
                    f"({h_band} vs {b_band})."
                )
            else:
                diff_summary = f"Headline and article body align in emotional tone ({h_tone})."
        elif h_tone and not b_tone:
            diff_summary = f"Only headline text was sufficient for analysis ({h_tone}); article body excerpt was too brief."
        else:
            diff_summary = "Combined article text analyzed."

        comparison = {
            "headline_tone": h_tone,
            "headline_secondary_emotions": (headline_res or {}).get("secondary_emotions", []),
            "headline_intensity_band": h_band,
            "body_tone": b_tone,
            "body_secondary_emotions": (body_res or {}).get("secondary_emotions", []),
            "body_intensity_band": b_band,
            "tone_differs": tone_differs,
            "headline_emotionally_intensified": bool(headline_more_intense or len(sensational_hits) > 0),
            "intensified_wording_cues": sensational_hits[:8],
            "summary": diff_summary,
            "disclaimer": "Emotionally strong or intensified headlines do NOT automatically indicate misinformation.",
        }

        return {
            "analysis_status": "completed",
            "language": overall["language"],
            "model_name": MODEL_NAME,
            "model_version": MODEL_VERSION,
            "dominant_emotion": overall["dominant_emotion"],
            "secondary_emotions": overall["secondary_emotions"],
            "detected_emotions": overall["detected_emotions"],
            "sentiment": overall["sentiment"],
            "intensity_band": overall["emotional_intensity"]["band"],
            "intensity_score": overall["emotional_intensity"]["score"],
            "subjectivity_label": overall["subjectivity"]["label"],
            "subjectivity_score": overall["subjectivity"]["score"],
            "dimensions": overall["dimensions"],
            "headline_emotion": {
                "dominant_emotion": h_tone,
                "secondary_emotions": (headline_res or {}).get("secondary_emotions", []),
                "intensity_band": h_band,
                "sentiment": (headline_res or {}).get("sentiment"),
                "matched_cues": (headline_res or {}).get("highlighted_cues", [])[:8],
            } if headline_res else None,
            "body_emotion": {
                "dominant_emotion": b_tone,
                "secondary_emotions": (body_res or {}).get("secondary_emotions", []),
                "intensity_band": b_band,
                "sentiment": (body_res or {}).get("sentiment"),
                "matched_cues": (body_res or {}).get("highlighted_cues", [])[:12],
            } if body_res else None,
            "headline_body_comparison": comparison,
            "distribution": overall["distribution"],
            "active_distribution": overall["active_distribution"],
            "supporting_excerpts": overall["supporting_excerpts"],
            "sentence_progression": overall["sentence_progression"],
            "uncertainty_notes": overall["uncertainty_notes"],
            "limitations": [
                "Textual emotion classification uses a bilingual EN/KN 22-class lexicon; probabilities are NOT externally calibrated on a human-annotated 22-class news dataset.",
                "Emotional language does NOT mean an article is biased, false, or manipulative.",
                "Vocal and facial emotion modalities are unavailable unless actual audio/video media is associated with this article.",
            ],
            "error_message": None,
            "analyzed_at": analyzed_at,
        }

    def analyze_audio_emotion(self, audio_path: Path, window_seconds: float = 5.0) -> Dict[str, Any]:
        """
        Genuine time-segmented vocal prosody, 120-point RMS waveform, and 16-band STFT
        frequency spectrum extraction via `librosa`. Supports ONLY acoustic prosody cues
        (never infers cognitive/social text emotions like Guilt or Nostalgia from raw audio).
        """
        if not audio_path.exists():
            return {"available": False, "status": "unavailable", "reason": "Audio file not found."}
        try:
            import librosa

            y, sr = librosa.load(str(audio_path), sr=16000, mono=True, duration=180.0)
            if y.size == 0:
                return {"available": False, "status": "unavailable", "reason": "Uploaded audio signal is empty."}

            duration = float(len(y) / sr)
            n_points = min(120, max(20, int(duration * 10)))
            chunk = max(1, len(y) // n_points)
            waveform = [
                round(float(np.sqrt(np.mean(y[i * chunk:(i + 1) * chunk] ** 2))), 4)
                for i in range(n_points)
            ]
            max_wf = max(waveform) or 1.0
            waveform_norm = [round(v / max_wf, 3) for v in waveform]

            # Genuine 16-band frequency spectrum derived from STFT magnitude
            stft_mag = np.abs(librosa.stft(y, n_fft=512, hop_length=256))
            mean_spec = np.mean(stft_mag, axis=1)
            bands = np.array_split(mean_spec[:256], 16)
            band_vals = [float(np.mean(b)) for b in bands]
            max_band = max(band_vals) or 1.0
            freq_spectrum = [
                {"band_hz": f"{int(i * (sr / 2) / 16)}-{int((i + 1) * (sr / 2) / 16)}", "energy": round(v / max_band, 3)}
                for i, v in enumerate(band_vals)
            ]

            win = max(2.0, min(window_seconds, duration if duration >= 2.0 else 2.0))
            step_samples = int(win * sr)
            timeline: List[Dict[str, Any]] = []
            cat_counts: Dict[str, float] = {c: 0.0 for c in VOCAL_SUPPORTED_CATEGORIES}

            for start_s in range(0, len(y), step_samples):
                seg = y[start_s:start_s + step_samples]
                if seg.size < int(0.3 * sr):
                    continue
                t_start = round(start_s / sr, 2)
                t_end = round((start_s + seg.size) / sr, 2)
                label_range = f"{int(t_start // 60):02d}:{int(t_start % 60):02d}–{int(t_end // 60):02d}:{int(t_end % 60):02d}"

                rms = float(np.mean(librosa.feature.rms(y=seg)[0]))
                db_val = float(20.0 * np.log10(max(rms, 1e-6)))
                zcr = float(np.mean(librosa.feature.zero_crossing_rate(y=seg)[0]))
                centroid = float(np.mean(librosa.feature.spectral_centroid(y=seg, sr=sr)[0]))
                f0 = librosa.yin(seg, fmin=65, fmax=400, sr=sr)
                voiced = f0[np.isfinite(f0) & (f0 > 70) & (f0 < 395)]
                pitch_std = float(np.std(voiced)) if voiced.size >= 4 else 0.0

                if db_val > -14.0 and pitch_std > 45.0:
                    cue_cat, cue_label = "Anger", "High-arousal / elevated vocal energy cues"
                elif db_val > -18.0 and centroid > 2600.0 and zcr > 0.09:
                    cue_cat, cue_label = "Fear", "Elevated vocal tension / alarm-related acoustic cues"
                elif db_val > -16.0 and pitch_std > 30.0:
                    cue_cat, cue_label = "Surprise", "Abrupt pitch excursion / surprise-related vocal cues"
                elif db_val < -28.0 and pitch_std < 18.0:
                    cue_cat, cue_label = "Sadness", "Low-energy / subdued vocal cadence"
                else:
                    cue_cat, cue_label = "Neutral", "Measured / neutral vocal cadence"

                cat_counts[cue_cat] += 1.0
                timeline.append(
                    {
                        "start_sec": t_start,
                        "end_sec": t_end,
                        "time_range": label_range,
                        "emotion": cue_cat,
                        "cue_description": cue_label,
                        "metrics": {
                            "loudness_db": round(db_val, 2),
                            "rms_energy": round(rms, 4),
                            "pitch_std_hz": round(pitch_std, 2),
                            "spectral_centroid_hz": round(centroid, 1),
                            "zero_crossing_rate": round(zcr, 4),
                        },
                    }
                )

            total_segs = max(1.0, sum(cat_counts.values()))
            dist = {k: round(v / total_segs, 3) for k, v in cat_counts.items()}
            dominant = max(VOCAL_SUPPORTED_CATEGORIES, key=lambda k: dist[k])

            return {
                "available": True,
                "status": "ok",
                "modality": "audio",
                "duration_seconds": round(duration, 2),
                "sample_rate_hz": sr,
                "dominant_emotion": dominant,
                "supported_categories": VOCAL_SUPPORTED_CATEGORIES,
                "unsupported_categories_note": "Acoustic prosody does NOT predict cognitive/social categories (e.g., Guilt, Shame, Trust, Curiosity, Nostalgia).",
                "distribution": dist,
                "waveform_envelope": waveform_norm,
                "frequency_spectrum": freq_spectrum,
                "timeline": timeline,
                "model_used": "librosa-prosodic-segmentation-2.8",
                "speech_cnn_lstm_checkpoint": {
                    "file_present": self.speech_ckpt.exists(),
                    "status": "archived_unverified_architecture",
                    "note": "Prosodic timeline and 16-band spectrum are computed directly from physical acoustic features.",
                },
                "disclaimer": "Vocal prosody reflects acoustic arousal/energy cues only; it does not prove a speaker's internal feelings.",
            }
        except Exception as exc:
            logger.warning("Audio emotion extraction failed: %s", exc)
            return {"available": False, "status": "unavailable", "reason": f"Audio emotion analysis failed ({type(exc).__name__})."}

    def analyze_video_facial_expressions(self, video_path: Path, max_frames: int = 8) -> Dict[str, Any]:
        """
        Extracts timestamped frames, detects faces via YuNet ONNX, and reports
        explicit appearance-based facial-expression visibility without claiming internal feelings.
        """
        cap = cv2.VideoCapture(str(video_path))
        if not cap.isOpened():
            return {"available": False, "status": "unavailable", "reason": "Could not open video for facial-expression sampling."}

        fps = float(cap.get(cv2.CAP_PROP_FPS) or 0.0)
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH) or 0)
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT) or 0)
        sample_count = min(max_frames, max(1, total_frames)) if total_frames > 0 else 1
        indices = (
            sorted({int(i * (total_frames - 1) / max(1, sample_count - 1)) for i in range(sample_count)})
            if total_frames > 1
            else [0]
        )

        det = None
        if self.yunet_path.exists():
            try:
                det = cv2.FaceDetectorYN.create(str(self.yunet_path), "", (width, height), score_threshold=0.5)
            except Exception:
                det = None

        frame_estimates: List[Dict[str, Any]] = []
        for idx in indices:
            cap.set(cv2.CAP_PROP_POS_FRAMES, idx)
            ok, frame = cap.read()
            if not ok or frame is None:
                continue
            ts = round(idx / fps, 2) if fps > 0 else 0.0
            faces_n = 0
            mouth_ratio = None
            if det is not None:
                det.setInputSize((frame.shape[1], frame.shape[0]))
                _, raw = det.detect(frame)
                if raw is not None and len(raw) > 0:
                    faces_n = len(raw)
                    row = raw[0]
                    eye_dist = float(np.hypot(row[4] - row[6], row[5] - row[7]))
                    mouth_w = float(np.hypot(row[10] - row[12], row[11] - row[13]))
                    if eye_dist > 1.0:
                        mouth_ratio = round(mouth_w / eye_dist, 3)

            frame_estimates.append(
                {
                    "frame_index": int(idx),
                    "timestamp_sec": ts,
                    "faces_detected": faces_n,
                    "mouth_to_eye_ratio": mouth_ratio,
                    "appearance_cue": (
                        "Wide mouth-landmark span (appearance cue only)"
                        if (mouth_ratio is not None and mouth_ratio > 0.88)
                        else ("Neutral facial landmark span" if faces_n > 0 else "No face detected")
                    ),
                }
            )
        cap.release()

        return {
            "available": True,
            "status": "ok",
            "modality": "video_facial_landmarks",
            "frames_sampled": len(frame_estimates),
            "frames_with_faces": sum(1 for f in frame_estimates if f["faces_detected"] > 0),
            "timeline": frame_estimates,
            "model_used": "opencv-yunet-landmark-geometry" if det is not None else "frame-sampler-no-face-detector",
            "supported_22class_mapping": False,
            "disclaimer": (
                "Facial landmark geometry provides visible appearance cues only and CANNOT infer a person's "
                "actual internal emotional state or map onto the 22 internal emotion categories."
            ),
        }

    def align_transcript_with_vocal_timeline(
        self,
        vocal_timeline: List[Dict[str, Any]],
        transcript_segments: List[Dict[str, Any]],
    ) -> List[Dict[str, Any]]:
        """Synchronize Whisper timestamped transcript segments onto librosa vocal prosody windows."""
        aligned: List[Dict[str, Any]] = []
        for win in vocal_timeline:
            w_start = float(win.get("start_sec", 0.0))
            w_end = float(win.get("end_sec", 0.0))
            overlapping_texts = []
            for seg in transcript_segments or []:
                s_start = float(seg.get("start_sec", 0.0))
                s_end = float(seg.get("end_sec", 0.0))
                if s_end >= w_start and s_start <= w_end:
                    txt = (seg.get("text") or "").strip()
                    if txt:
                        overlapping_texts.append(txt)
            joined = " ".join(overlapping_texts).strip()
            text_emo = self.analyze_text_emotion(joined) if joined else None
            aligned.append(
                {
                    **win,
                    "transcript_excerpt": joined or None,
                    "textual_emotion": text_emo["dominant_emotion"] if (text_emo and text_emo.get("available")) else None,
                    "textual_secondary_emotions": text_emo.get("secondary_emotions", []) if (text_emo and text_emo.get("available")) else [],
                    "textual_cues": (text_emo.get("highlighted_cues") or [])[:6] if (text_emo and text_emo.get("available")) else [],
                }
            )
        return aligned

    def run_multimodal_emotion_analysis(
        self,
        text: Optional[str] = None,
        audio_path: Optional[Path] = None,
        video_path: Optional[Path] = None,
        title: str = "Emotion Analysis",
        user_id: Optional[str] = None,
        transcript_segments: Optional[List[Dict[str, Any]]] = None,
    ) -> Dict[str, Any]:
        analysis_id = f"EMO-{datetime.now(timezone.utc).strftime('%Y%m%d%H%M%S')}-{uuid.uuid4().hex[:6].upper()}"
        created_at = datetime.now(timezone.utc).isoformat()

        textual = self.analyze_text_emotion(text) if (text and text.strip()) else {
            "available": False,
            "status": "not_provided",
            "modality": "text",
            "reason": "No text or speech transcript was available for textual emotion estimation.",
        }
        if audio_path:
            vocal = self.analyze_audio_emotion(audio_path)
            if vocal.get("available"):
                vocal["status"] = "ok"
                if transcript_segments:
                    vocal["aligned_timeline"] = self.align_transcript_with_vocal_timeline(
                        vocal.get("timeline", []), transcript_segments
                    )
            else:
                vocal["status"] = "unavailable"
        else:
            vocal = {
                "available": False,
                "status": "not_provided",
                "modality": "audio_prosody",
                "reason": "No audio file or extracted video audio track was provided for vocal emotion estimation.",
            }

        if video_path:
            facial = self.analyze_video_facial_expressions(video_path)
            facial["status"] = "ok" if facial.get("available") else "unavailable"
        else:
            facial = {
                "available": False,
                "status": "not_provided",
                "modality": "video_facial_landmarks",
                "reason": "No video file was provided for visible facial-expression estimation.",
            }

        # Combine ONLY validated available modalities transparently — NEVER silently fall back to Neutral!
        modalities_used: List[str] = []
        weights: List[tuple] = []
        if textual.get("available"):
            modalities_used.append("text")
            weights.append((0.65, textual["distribution"]))
        if vocal.get("available"):
            modalities_used.append("audio_prosody")
            weights.append((0.35, vocal["distribution"]))
        if facial.get("available"):
            modalities_used.append("video_facial_landmarks")

        if weights:
            combined_dist: Dict[str, float] = {c: 0.0 for c in EMOTION_CATEGORIES}
            w_sum = sum(w for w, _ in weights)
            for c in EMOTION_CATEGORIES:
                combined_dist[c] = round(sum(w * d.get(c, 0.0) for w, d in weights) / max(w_sum, 1e-6), 3)
            ranked = sorted(
                ((c, combined_dist[c]) for c in EMOTION_CATEGORIES if combined_dist[c] > 0),
                key=lambda kv: (-kv[1], kv[0]),
            )
            non_neut = [c for c, sc in ranked if c != "Neutral" and sc >= 0.12]
            if non_neut:
                combined_dominant = non_neut[0]
                combined_secondary = non_neut[1:4]
            else:
                combined_dominant = ranked[0][0] if ranked else "Neutral"
                combined_secondary = []
            combined_available = True
            comb_method = "weighted_text_vocal_estimate" if len(weights) == 2 else "single_modality_passthrough"
            comb_note = (
                "Combined transparently from available textual (22-class) and vocal prosody (6 acoustic categories) modalities; "
                "visible facial-expression landmarks are always reported separately without inferring internal psychological states."
                if len(weights) == 2
                else "Single-modality passthrough without inventing scores for missing modalities."
            )
        else:
            combined_dist = {}
            combined_dominant = "UNAVAILABLE"
            combined_secondary = []
            combined_available = False
            comb_method = "unavailable"
            comb_note = (
                "No combined emotional summary is generated because neither text nor vocal prosody produced valid output. "
                "TruthLens NEVER silently replaces missing modality outputs with Neutral."
            )

        model_limitations = [
            "Emotion Intelligence supports a 22-category multi-label textual taxonomy and 6 acoustic prosody cues ONLY.",
            "It NEVER generates truth verdicts, credibility scores, or misinformation determinations.",
            "It NEVER infers a person's actual internal psychological state, honesty, or mental health.",
            "Missing or unavailable modalities are explicitly reported as unavailable rather than defaulted to Neutral.",
            "Real-world human-annotated 22-class English/Kannada calibration remains pending.",
        ]

        result = {
            "analysis_id": analysis_id,
            "created_at": created_at,
            "title": title,
            "truth_verdict_generated": False,
            "taxonomy_version": MODEL_VERSION,
            "taxonomy_size": len(EMOTION_CATEGORIES),
            "modalities_analyzed": modalities_used,
            "all_three_modalities_available": bool(
                textual.get("available") and vocal.get("available") and facial.get("available")
            ),
            "combined_tone": {
                "available": combined_available,
                "combination_method": comb_method,
                "dominant_emotion": combined_dominant,
                "secondary_emotions": combined_secondary,
                "distribution": combined_dist,
                "active_distribution": {k: v for k, v in combined_dist.items() if v > 0},
                "note": comb_note,
            },
            "textual_emotion": textual,
            "vocal_emotion": vocal,
            "facial_expression_estimate": facial,
            "model_limitations": model_limitations,
            "separation_disclaimer": (
                "Emotion Intelligence and Multimodal Fact Verification are strictly independent modules. "
                "Emotionally charged language, vocal intensity, or facial expressions do NOT prove misinformation or truth, "
                "and do NOT constitute a psychological diagnosis."
            ),
        }

        self._persist_emotion(result, user_id=user_id)
        return result

    def _persist_emotion(self, result: Dict[str, Any], user_id: Optional[str] = None) -> None:
        lang = ((result.get("textual_emotion") or {}).get("language") or {}).get("code", "unknown")
        with self.db.connection() as conn:
            conn.execute(
                """
                INSERT INTO emotion_analyses (
                    id, user_id, title, modalities_json, language, dominant_emotion,
                    distribution_json, result_json, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    result["analysis_id"],
                    user_id,
                    result["title"],
                    json.dumps(result["modalities_analyzed"]),
                    lang,
                    result["combined_tone"]["dominant_emotion"],
                    json.dumps(result["combined_tone"]["distribution"]),
                    json.dumps(result, ensure_ascii=False),
                    result["created_at"],
                ),
            )

    def list_history(
        self,
        limit: int = 20,
        viewer_id: Optional[str] = None,
        viewer_role: str = "anonymous",
    ) -> List[Dict[str, Any]]:
        lim = max(1, min(100, limit))
        with self.db.connection() as conn:
            if viewer_role == "admin":
                rows = conn.execute(
                    """
                    SELECT id, title, modalities_json, language, dominant_emotion, distribution_json, created_at
                    FROM emotion_analyses ORDER BY created_at DESC LIMIT ?
                    """,
                    (lim,),
                ).fetchall()
            elif viewer_id:
                rows = conn.execute(
                    """
                    SELECT id, title, modalities_json, language, dominant_emotion, distribution_json, created_at
                    FROM emotion_analyses WHERE user_id IS NULL OR user_id = ?
                    ORDER BY created_at DESC LIMIT ?
                    """,
                    (viewer_id, lim),
                ).fetchall()
            else:
                rows = conn.execute(
                    """
                    SELECT id, title, modalities_json, language, dominant_emotion, distribution_json, created_at
                    FROM emotion_analyses WHERE user_id IS NULL
                    ORDER BY created_at DESC LIMIT ?
                    """,
                    (lim,),
                ).fetchall()
        out = []
        for r in rows:
            d = dict(r)
            d["modalities"] = json.loads(d.pop("modalities_json", "[]"))
            d["distribution"] = json.loads(d.pop("distribution_json", "{}"))
            out.append(d)
        return out


emotion_service = EmotionService()
