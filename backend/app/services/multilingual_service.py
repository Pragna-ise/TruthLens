"""
TruthLens 2.0 Multilingual Service (English & Kannada First-Class Support)
--------------------------------------------------------------------------
Provides:
1. Deterministic Unicode + lexical language detection (English, Kannada, Mixed/Code-switched).
2. Language-specific preprocessing & normalization (Kannada ZWJ/ZWNJ, numerals, NFC).
3. Cross-lingual English <-> Kannada term/entity/concept alignment and Kannada-to-Latin
   transliteration so cross-lingual retrieval works reliably both with and without PyTorch.
4. Bilingual English & Kannada explanation rendering.
"""

from __future__ import annotations

import re
import unicodedata
from typing import Any, Dict, List, Set, Tuple

# Kannada Unicode block: U+0C80..U+0CFF
_KANNADA_RE = re.compile(r"[\u0C80-\u0CFF]")
_LATIN_RE = re.compile(r"[A-Za-z]")
_KANNADA_DIGITS = str.maketrans("೦೧೨೩೪೫೬೭೮೯", "0123456789")

# Grounded domain & civic bilingual glossary (Kannada -> English canonical terms)
KN_TO_EN_GLOSSARY: Dict[str, List[str]] = {
    "ಕರ್ನಾಟಕ": ["karnataka"],
    "ಬೆಂಗಳೂರು": ["bengaluru", "bangalore"],
    "ಭಾರತ": ["india", "indian"],
    "ಕೇಂದ್ರ": ["central", "union"],
    "ಸರ್ಕಾರ": ["government", "govt"],
    "ಸರಕಾರ": ["government", "govt"],
    "ಬಜೆಟ್": ["budget"],
    "ಕೇಂದ್ರ ಬಜೆಟ್": ["union budget"],
    "ರಾಜ್ಯ ಬಜೆಟ್": ["state budget", "karnataka budget"],
    "ತೆರಿಗೆ": ["tax", "gst"],
    "ಜಿಎಸ್‌ಟಿ": ["gst", "tax"],
    "ಜಿಎಸ್ಟಿ": ["gst", "tax"],
    "ನೀರು": ["water"],
    "ನೀರಿನ": ["water"],
    "ಕುಡಿಯುವ ನೀರು": ["drinking water"],
    "ನೀರಿನ ಬಿಕ್ಕಟ್ಟು": ["water crisis"],
    "ಬಿಕ್ಕಟ್ಟು": ["crisis", "shortage"],
    "ಕಾವೇರಿ": ["cauvery", "kaveri"],
    "ಅಣೆಕಟ್ಟು": ["dam", "reservoir"],
    "ಕೆಆರ್‌ಎಸ್": ["krs", "dam"],
    "ಟ್ಯಾಂಕರ್": ["tanker"],
    "ನೀಟ್": ["neet", "exam"],
    "ಪರೀಕ್ಷೆ": ["exam", "examination"],
    "ಪ್ರಶ್ನೆ ಪತ್ರಿಕೆ": ["question paper", "paper"],
    "ಸೋರಿಕೆ": ["leak", "leaked"],
    "ರದ್ದು": ["cancelled", "canceled"],
    "ವಯನಾಡ್": ["wayanad"],
    "ಭೂಕುಸಿತ": ["landslide", "disaster"],
    "ಚಂದ್ರಯಾನ": ["chandrayaan", "lunar", "isro"],
    "ಇಸ್ರೋ": ["isro"],
    "ಚುನಾವಣೆ": ["election", "elections", "lok sabha"],
    "ಲೋಕಸಭೆ": ["lok sabha", "parliament"],
    "ಗ್ಯಾರಂಟಿ": ["guarantee", "guarantees", "scheme"],
    "ಯೋಜನೆ": ["scheme", "program"],
    "ಸಾಲ": ["loan", "debt"],
    "ಮನ್ನಾ": ["waiver", "waived"],
    "ಸಾಲ ಮನ್ನಾ": ["loan waiver"],
    "ವಿದ್ಯಾರ್ಥಿ": ["student", "students"],
    "ವಿದ್ಯಾರ್ಥಿಗಳ": ["students"],
    "ರೈತ": ["farmer", "farmers"],
    "ರೈತರ": ["farmers"],
    "ಪೊಲೀಸ್": ["police"],
    "ಕರ್ಫ್ಯೂ": ["curfew"],
    "ಗಲಭೆ": ["riot", "violence"],
    "ಹಿಂಸಾಚಾರ": ["violence"],
    "ಅಯೋಧ್ಯೆ": ["ayodhya"],
    "ರಾಮ ಮಂದಿರ": ["ram mandir", "temple"],
    "ಬಂಡವಾಳ": ["capital", "capex"],
    "ವೆಚ್ಚ": ["expenditure", "spending"],
    "ಲಕ್ಷ": ["lakh"],
    "ಕೋಟಿ": ["crore"],
    "ರುಪಾಯಿ": ["rupees", "rs"],
    "ರೂಪಾಯಿ": ["rupees", "rs"],
    "ರೂ": ["rs", "rupees"],
    "ಉಚಿತ": ["free"],
    "ಎಲ್ಲಾ": ["all", "every"],
    "ಸಂಪೂರ್ಣ": ["complete", "all", "100%"],
    "ನಿಜ": ["true", "real"],
    "ಸುಳ್ಳು": ["false", "fake"],
    "ಇಲ್ಲ": ["no", "not"],
    "ಅಲ್ಲ": ["not"],
    "ಮುಖ್ಯಮಂತ್ರಿ": ["chief minister", "cm"],
    "ಪ್ರಧಾನಿ": ["prime minister", "pm"],
    "ಸಚಿವ": ["minister"],
    "ನ್ಯಾಯಾಲಯ": ["court", "supreme court"],
    "ಸುಪ್ರೀಂ ಕೋರ್ಟ್": ["supreme court"],
    "ಬ್ಯಾಂಕ್": ["bank"],
    "ಪಿಂಚಣಿ": ["pension", "pensions"],
    "ಉಳಿತಾಯ": ["savings"],
    "ಬಡ್ಡಿ": ["interest"],
    "ಅಪರಾಧ": ["crime", "ncrb"],
    "ಸೈಬರ್": ["cyber"],
    "ವಿಜೃಂಭಣೆ": ["celebration"],
    "ತಮಿಳುನಾಡು": ["tamil nadu"],
    "ಮಳೆ": ["rain", "rainfall"],
    "ಪ್ರವಾಹ": ["flood"],
    "ವಿದ್ಯುತ್": ["electricity", "power"],
    "ಬಸ್": ["bus"],
    "ಮಹಿಳೆ": ["women", "woman"],
    "ಮಹಿಳೆಯರಿಗೆ": ["women"],
    "ಶಕ್ತಿ": ["shakti"],
    "ಗೃಹಲಕ್ಷ್ಮಿ": ["gruha lakshmi"],
    "ಗೃಹಜ್ಯೋತಿ": ["gruha jyothi"],
    "ಬರ": ["drought"],
    "ಬರ ಪರಿಹಾರ": ["drought relief"],
    "ಪರಿಹಾರ": ["relief", "compensation", "assistance"],
    "ತಾಲೂಕು": ["taluk", "taluks"],
    "ಎನ್‌ಡಿಆರ್‌ಎಫ್": ["ndrf"],
    "ಆರ್‌ಬಿಐ": ["rbi", "reserve bank"],
    "ಮೆಟ್ರೋ": ["metro"],
    "ರೈಲು": ["train", "railway"],
    "ವಿಮಾನ": ["flight", "airport"],
    "ಆಸ್ಪತ್ರೆ": ["hospital"],
    "ಲಸಿಕೆ": ["vaccine", "vaccination"],
    "ಪೆಟ್ರೋಲ್": ["petrol", "fuel"],
    "ಡೀಸೆಲ್": ["diesel", "fuel"],
    "ಹಣದುಬ್ಬರ": ["inflation"],
    "ಜಿಡಿಪಿ": ["gdp"],
    "ಕೃಷಿ": ["agriculture", "farming"],
}

# Build reverse EN -> KN lookup
EN_TO_KN_GLOSSARY: Dict[str, List[str]] = {}
for kn_term, en_terms in KN_TO_EN_GLOSSARY.items():
    for en_term in en_terms:
        EN_TO_KN_GLOSSARY.setdefault(en_term, []).append(kn_term)

# Basic Kannada script to Latin phonetic map for named-entity matching across scripts
_KN_VOWELS = {
    "ಅ": "a", "ಆ": "aa", "ಇ": "i", "ಈ": "ee", "ಉ": "u", "ಊ": "oo",
    "ಋ": "ru", "ಎ": "e", "ಏ": "e", "ಐ": "ai", "ಒ": "o", "ಓ": "o", "ಔ": "au",
}
_KN_MATRAS = {
    "ಾ": "a", "ಿ": "i", "ೀ": "ee", "ು": "u", "ೂ": "oo", "ೃ": "ru",
    "ೆ": "e", "ೇ": "e", "ೈ": "ai", "ೊ": "o", "ೋ": "o", "ೌ": "au",
    "ಂ": "m", "ಃ": "h", "್": "",
}
_KN_CONSONANTS = {
    "ಕ": "k", "ಖ": "kh", "ಗ": "g", "ಘ": "gh", "ಙ": "ng",
    "ಚ": "ch", "ಛ": "chh", "ಜ": "j", "ಝ": "jh", "ಞ": "ny",
    "ಟ": "t", "ಠ": "th", "ಡ": "d", "ಢ": "dh", "ಣ": "n",
    "ತ": "t", "ಥ": "th", "ದ": "d", "ಧ": "dh", "ನ": "n",
    "ಪ": "p", "ಫ": "ph", "ಬ": "b", "ಭ": "bh", "ಮ": "m",
    "ಯ": "y", "ರ": "r", "ಱ": "r", "ಲ": "l", "ವ": "v",
    "ಶ": "sh", "ಷ": "sh", "ಸ": "s", "ಹ": "h", "ಳ": "l",
}

VERDICT_LABELS_KN: Dict[str, str] = {
    "SUPPORTED": "ಸಾಕ್ಷ್ಯದಿಂದ ಬೆಂಬಲಿತವಾಗಿದೆ (Supported)",
    "CONTRADICTED": "ಸಾಕ್ಷ್ಯಕ್ಕೆ ವಿರುದ್ಧವಾಗಿದೆ (Contradicted)",
    "MISLEADING_CONTEXT": "ದಾರಿತಪ್ಪಿಸುವ ಸಂದರ್ಭ (Misleading Context)",
    "PARTIALLY_SUPPORTED": "ಭಾಗಶಃ ಬೆಂಬಲಿತವಾಗಿದೆ (Partially Supported)",
    "OUTDATED_INFORMATION": "ಹಳೆಯ ಮಾಹಿತಿ (Outdated Information)",
    "OPINION_OR_NON_FACTUAL": "ಅಭಿಪ್ರಾಯ / ಸತ್ಯಾಸತ್ಯತೆಗೆ ಒಳಪಡದ ಹೇಳಿಕೆ (Opinion / Non-factual)",
    "SATIRE_OR_PARODY": "ವಿಡಂಬನೆ / ಹಾಸ್ಯ (Satire or Parody)",
    "UNVERIFIABLE": "ಪರಿಶೀಲಿಸಲು ಸಾಧ್ಯವಿಲ್ಲ (Unverifiable)",
    "INSUFFICIENT_EVIDENCE": "ಸಾಕಷ್ಟು ಸಾಕ್ಷ್ಯ ಲಭ್ಯವಿಲ್ಲ (Insufficient Evidence)",
}


class MultilingualService:
    """First-class English and Kannada preprocessing, detection, and cross-lingual bridging."""

    def normalize_text(self, text: str) -> str:
        if not text:
            return ""
        cleaned = unicodedata.normalize("NFC", text)
        # Normalize Kannada digits to ASCII digits for consistent numerical comparison
        cleaned = cleaned.translate(_KANNADA_DIGITS)
        # Remove zero-width non-joiner / joiner artifacts that break matching
        cleaned = cleaned.replace("\u200c", "").replace("\u200d", "").replace("\ufeff", "")
        cleaned = re.sub(r"\s+", " ", cleaned).strip()
        return cleaned

    def detect_language(self, text: str) -> Dict[str, Any]:
        """
        Detect language deterministically using script composition and lexical cues.
        Returns language code ('en', 'kn', 'mixed', 'unknown'), display name, script ratios,
        and confidence.
        """
        cleaned = self.normalize_text(text)
        if not cleaned:
            return {
                "code": "unknown",
                "name": "Unknown",
                "kannada_ratio": 0.0,
                "latin_ratio": 0.0,
                "confidence": 0.0,
                "is_code_switched": False,
            }

        kn_chars = len(_KANNADA_RE.findall(cleaned))
        latin_chars = len(_LATIN_RE.findall(cleaned))
        total_alpha = kn_chars + latin_chars

        if total_alpha == 0:
            return {
                "code": "unknown",
                "name": "Unknown",
                "kannada_ratio": 0.0,
                "latin_ratio": 0.0,
                "confidence": 0.0,
                "is_code_switched": False,
            }

        kn_ratio = kn_chars / total_alpha
        latin_ratio = latin_chars / total_alpha

        if kn_ratio >= 0.70:
            code, name, conf, mixed = "kn", "Kannada", round(min(0.99, kn_ratio), 3), False
        elif latin_ratio >= 0.80:
            code, name, conf, mixed = "en", "English", round(min(0.99, latin_ratio), 3), False
        elif kn_chars >= 3 and latin_chars >= 3:
            code = "mixed"
            name = "Kannada-English (Code-Switched)"
            conf = round(max(kn_ratio, latin_ratio), 3)
            mixed = True
        elif kn_chars > latin_chars:
            code, name, conf, mixed = "kn", "Kannada", round(kn_ratio, 3), False
        else:
            code, name, conf, mixed = "en", "English", round(latin_ratio, 3), False

        return {
            "code": code,
            "name": name,
            "kannada_ratio": round(kn_ratio, 3),
            "latin_ratio": round(latin_ratio, 3),
            "confidence": conf,
            "is_code_switched": mixed,
        }

    def transliterate_kannada_to_latin(self, text: str) -> str:
        """Lightweight rule-based Kannada script to Latin phonetic transliteration."""
        out: List[str] = []
        i = 0
        n = len(text)
        while i < n:
            ch = text[i]
            if ch in _KN_CONSONANTS:
                base = _KN_CONSONANTS[ch]
                if i + 1 < n and text[i + 1] in _KN_MATRAS:
                    out.append(base + _KN_MATRAS[text[i + 1]])
                    i += 2
                else:
                    out.append(base + "a")
                    i += 1
            elif ch in _KN_VOWELS:
                out.append(_KN_VOWELS[ch])
                i += 1
            elif ch in _KN_MATRAS:
                out.append(_KN_MATRAS[ch])
                i += 1
            else:
                out.append(ch)
                i += 1
        return "".join(out)

    def tokenize(self, text: str) -> List[str]:
        """Unicode-safe tokenizer preserving English words, numbers, and Kannada tokens."""
        norm = self.normalize_text(text).lower()
        return re.findall(r"[\u0C80-\u0CFF]+|[a-z0-9]+(?:\.[0-9]+)?", norm)

    def expand_cross_lingual_terms(self, text: str) -> Tuple[List[str], Dict[str, List[str]]]:
        """
        Expand query/document tokens across English and Kannada using the domain glossary
        plus phonetic transliteration for Kannada words.
        Returns (expanded_tokens, matched_cross_lingual_mappings).
        """
        norm = self.normalize_text(text)
        lower = norm.lower()
        base_tokens = self.tokenize(norm)
        expanded: List[str] = list(base_tokens)
        mappings: Dict[str, List[str]] = {}

        # Phrase & word glossary matches (KN -> EN)
        for kn_term, en_equivalents in KN_TO_EN_GLOSSARY.items():
            if kn_term in norm:
                mappings[kn_term] = en_equivalents
                for eq in en_equivalents:
                    expanded.extend(self.tokenize(eq))

        # Word/phrase glossary matches (EN -> KN)
        for en_term, kn_equivalents in EN_TO_KN_GLOSSARY.items():
            if re.search(r"\b" + re.escape(en_term) + r"\b", lower):
                mappings[en_term] = kn_equivalents[:3]
                for kn_eq in kn_equivalents[:3]:
                    expanded.extend(self.tokenize(kn_eq))

        # Phonetic transliteration of Kannada tokens for proper-noun matching (e.g. Bengaluru/Wayanad/Modi)
        for tok in base_tokens:
            if _KANNADA_RE.search(tok) and len(tok) >= 2:
                translit = re.sub(r"[^a-z0-9]", "", self.transliterate_kannada_to_latin(tok).lower())
                if len(translit) >= 3:
                    expanded.append(translit)

        return expanded, mappings

    def translate_summary_to_kannada(
        self,
        verdict: str,
        supporting_count: int,
        contradicting_count: int,
        total_relevant: int,
        claim_text: str,
    ) -> str:
        """Produce a clear, non-fabricated Kannada explanation summarizing actual evidence counts."""
        label_kn = VERDICT_LABELS_KN.get(verdict, verdict)
        if verdict == "INSUFFICIENT_EVIDENCE":
            return (
                f"ತೀರ್ಮಾನ: {label_kn}. "
                f"ಈ ಹೇಳಿಕೆಯನ್ನು ದೃಢೀಕರಿಸಲು ಅಥವಾ ತಿರಸ್ಕರಿಸಲು ನಮ್ಮ ಪರಿಶೀಲಿತ ದಾಖಲೆಗಳಲ್ಲಿ ಸಾಕಷ್ಟು ನೇರ ಸಾಕ್ಷ್ಯ ಲಭ್ಯವಿಲ್ಲ "
                f"(ಸಂಬಂಧಿತ ದಾಖಲೆಗಳು: {total_relevant}). ಸಾಕ್ಷ್ಯದ ಕೊರತೆಯಿಂದಾಗಿ ಸತ್ಯ ಅಥವಾ ಸುಳ್ಳು ಎಂದು ತೀರ್ಮಾನಿಸಲಾಗಿಲ್ಲ."
            )
        if verdict == "OPINION_OR_NON_FACTUAL":
            return (
                f"ತೀರ್ಮಾನ: {label_kn}. "
                "ಈ ವಾಕ್ಯವು ವೈಯಕ್ತಿಕ ಅಭಿಪ್ರಾಯ, ಭವಿಷ್ಯವಾಣಿ ಅಥವಾ ಪ್ರಶ್ನೆಯಂತಿದ್ದು, ಪರಿಶೀಲಿಸಬಹುದಾದ ಸತ್ಯಾಂಶದ ಹೇಳಿಕೆಯಲ್ಲ."
            )
        if verdict == "SATIRE_OR_PARODY":
            return (
                f"ತೀರ್ಮಾನ: {label_kn}. "
                "ಈ ವಿಷಯವು ವಿಡಂಬನೆ ಅಥವಾ ಹಾಸ್ಯದ ಸೂಚನೆಗಳನ್ನು ಹೊಂದಿದ್ದು, ಇದನ್ನು ವಾಸ್ತವ ಸುದ್ದಿಯಾಗಿ ಪರಿಗಣಿಸಬಾರದು."
            )
        return (
            f"ತೀರ್ಮಾನ: {label_kn}. "
            f"ಒಟ್ಟು {total_relevant} ಸಂಬಂಧಿತ ಮೂಲಗಳನ್ನು ಪರಿಶೀಲಿಸಲಾಗಿದೆ "
            f"(ಬೆಂಬಲಿಸುವ ಮೂಲಗಳು: {supporting_count}, ವಿರೋಧಿಸುವ ಮೂಲಗಳು: {contradicting_count}). "
            "ವಿವರವಾದ ಮೂಲ ಲಿಂಕ್‌ಗಳು ಮತ್ತು ಉಲ್ಲೇಖಗಳನ್ನು ಕೆಳಗೆ ಪರಿಶೀಲಿಸಿ."
        )

    def build_language_stage_trace(
        self,
        detected_lang: Dict[str, Any],
        requested_lang: str,
        evidence_languages: List[str],
        cross_lingual_used: bool,
    ) -> Dict[str, Any]:
        """Explicitly record language provenance at every pipeline stage without replacing original text."""
        ev_langs = sorted({l for l in evidence_languages if l})
        return {
            "original_input_preserved": True,
            "detected_input_language": detected_lang.get("code", "unknown"),
            "requested_language": requested_lang,
            "is_code_switched": bool(detected_lang.get("is_code_switched")),
            "evidence_languages_retrieved": ev_langs,
            "cross_lingual_bridging_used": cross_lingual_used,
            "explanation_languages_provided": ["en", "kn"],
            "translation_uncertainty_note": (
                "Cross-lingual EN↔KN lexical/semantic alignment was used; original Kannada text is preserved verbatim and not replaced by a guessed translation."
                if cross_lingual_used or detected_lang.get("code") in ("kn", "mixed")
                else None
            ),
        }

    def get_asr_status(self) -> Dict[str, Any]:
        """Honest availability check for Kannada ASR engines (Whisper / IndicWhisper)."""
        whisper_available = False
        reason = None
        try:
            import whisper  # noqa: F401
            whisper_available = True
        except Exception as exc:
            reason = f"Whisper/PyTorch runtime unavailable ({type(exc).__name__}: {str(exc)[:140]})"

        return {
            "kannada_text_processing": "available",
            "kannada_ocr_engine": "check_multimodal_status",
            "whisper_asr": {
                "available": whisper_available,
                "models_cached": ["base", "tiny"],
                "indic_whisper_configured": False,
                "reason": reason,
            },
        }


multilingual_service = MultilingualService()
