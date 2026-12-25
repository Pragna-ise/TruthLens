"""
TruthLens 2.0 Claim Extraction & Statement Classification Service (Part 6.1)
----------------------------------------------------------------------------
Extracts atomic factual claims from plain text, headlines, articles, or transcripts.
Separates:
  - factual_claim
  - opinion
  - prediction
  - question
  - satire
  - rhetorical / non_verifiable
Extracts structured entities (people, organizations, locations, dates, quantities,
universal quantifiers, negation markers).
"""

from __future__ import annotations

import re
from typing import Any, Dict, List

from .multilingual_service import multilingual_service

# Statement type cues
OPINION_MARKERS = [
    "i think", "i believe", "in my opinion", "in my view", "seems to me",
    "should be", "must be", "ought to", "worst ever", "best ever", "terrible",
    "disgraceful", "pathetic", "amazing", "horrible", "unfair", "shameful",
    "ನನ್ನ ಅಭಿಪ್ರಾಯದಲ್ಲಿ", "ನನಗೆ ಅನಿಸುತ್ತದೆ", "ಆಗಿರಬೇಕು", "ಕೆಟ್ಟದ್ದು",
]

PREDICTION_MARKERS = [
    "will soon", "might happen", "could soon", "expected to", "likely to",
    "predicted to", "forecast", "may collapse", "going to win", "will win",
    "in the coming months", "by next year", "ಆಗಲಿದೆ", "ಸಂಭವವಿದೆ", "ನಿರೀಕ್ಷಿಸಲಾಗಿದೆ",
]

SATIRE_MARKERS = [
    "#satire", "#parody", "satire:", "parody:", "april fools", "the onion",
    "babylon bee", "the fauxy", "faking news", "onion news", "ವಿಡಂಬನೆ", "ಹಾಸ್ಯ",
]

RHETORICAL_PATTERNS = [
    r"^(welcome to|good evening|good morning|namaskara|ನಮಸ್ಕಾರ|hello viewers|subscribe|like and share|stay tuned|breaking news)$",
    r"^(watch live|follow us|click here|read more)",
]

UNIVERSAL_QUANTIFIERS = [
    "all", "every", "100%", "everyone", "always", "never", "zero", "completely",
    "entire", "blanket", "unconditional", "nationwide", "statewide",
    "ಎಲ್ಲಾ", "ಸಂಪೂರ್ಣ", "ಯಾವುದೇ", "ಪ್ರತಿಯೊಬ್ಬ",
]

NEGATION_CUES = [
    "not", "no", "never", "none", "without", "denied", "denies", "refuted",
    "false", "fake", "hoax", "zero", "cancelled", "rejected", "baseless",
    "ಇಲ್ಲ", "ಅಲ್ಲ", "ಸುಳ್ಳು", "ರದ್ದು", "ನಿರಾಕರಿಸಿದೆ",
]

CURRENT_INFO_MARKERS = [
    "today", "currently", "right now", "this week", "this month", "breaking",
    "just announced", "ongoing", "latest", "2026", "2027",
    "ಇಂದು", "ಈಗ", "ಇತ್ತೀಚೆಗೆ", "ಪ್ರಸ್ತುತ", "ಈ ವಾರ",
]

KNOWN_ORGANIZATIONS = [
    "PIB", "Press Information Bureau", "NTA", "National Testing Agency",
    "Supreme Court", "ISRO", "RBI", "Reserve Bank of India", "NCRB",
    "Election Commission", "ECI", "BWSSB", "CWMA", "KSRTC", "PTI", "ANI",
    "BOOM Live", "Alt News", "Factly", "Vishvas News", "WHO", "UN",
    "Karnataka Police", "Bengaluru Police", "Ministry of Finance",
    "Central Government", "Karnataka Government", "State Government",
    "NDTV", "India Today", "Republic TV", "Times Now", "TV9 Kannada",
    "Public TV", "Suvarna News", "Kasthuri News",
    "ಇಸ್ರೋ", "ಸುಪ್ರೀಂ ಕೋರ್ಟ್", "ಸರ್ಕಾರ", "ಪೊಲೀಸ್",
]

KNOWN_LOCATIONS = [
    "India", "Karnataka", "Bengaluru", "Bangalore", "New Delhi", "Delhi",
    "Wayanad", "Kerala", "Tamil Nadu", "Ayodhya", "Uttar Pradesh", "Bihar",
    "Mandya", "Mysuru", "Hassan", "Cauvery", "KRS", "Majestic", "Town Hall",
    "Punjab", "Chhattisgarh", "Jammu", "Kashmir", "Maharashtra", "Mumbai",
    "Telangana", "Hyderabad", "Andhra Pradesh", "Gujarat", "Rajasthan",
    "West Bengal", "Kolkata", "Chennai", "Odisha", "Assam", "Haryana",
    "ಬೆಂಗಳೂರು", "ಕರ್ನಾಟಕ", "ಭಾರತ", "ವಯನಾಡ್", "ಕಾವೇರಿ", "ಅಯೋಧ್ಯೆ", "ತಮಿಳುನಾಡು",
]

KNOWN_EVENTS = [
    "Union Budget", "Karnataka State Budget", "Cauvery Water Dispute",
    "Bengaluru Water Crisis", "Wayanad Landslide", "NEET UG", "Chandrayaan-3",
    "Karnataka Guarantees", "Lok Sabha Elections", "Ayodhya Ram Mandir",
]

DATE_PATTERNS = [
    r"\b(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|Jul(?:y)?|Aug(?:ust)?|Sep(?:tember)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)\s+\d{1,2},?\s+\d{4}\b",
    r"\b\d{1,2}\s+(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|Jul(?:y)?|Aug(?:ust)?|Sep(?:tember)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)\s+\d{4}\b",
    r"\b\d{4}-\d{2}-\d{2}\b",
    r"\b(?:19|20)\d{2}(?:-\d{2})?\b",
]

QUANTITY_PATTERN = re.compile(
    r"(?:Rs\.?|INR|₹|\$|USD)?\s*\d+(?:,\d+)*(?:\.\d+)?\s*"
    r"(?:lakh\s+crore|crore|lakh|million|billion|thousand|percent|%|TMC|km|kg|hours|days|years|ಲಕ್ಷ\s+ಕೋಟಿ|ಕೋಟಿ|ಲಕ್ಷ)?",
    re.IGNORECASE,
)


class ClaimService:
    """Extracts atomic statements, classifies check-worthiness, and extracts structured entities."""

    def split_atomic_statements(self, text: str) -> List[str]:
        norm = multilingual_service.normalize_text(text)
        if not norm:
            return []
        # Split on sentence boundaries (. ! ? | newline / Kannada danda ।)
        raw_parts = re.split(r"(?<=[.!?।])\s+|\n+", norm)
        statements: List[str] = []
        seen_sigs: set = set()
        for part in raw_parts:
            p = part.strip(" \t\r\n-•*")
            if len(p) < 6:
                continue
            # Also split long compound sentences joined by "; "
            candidates = [sub.strip() for sub in p.split("; ") if len(sub.strip()) >= 8] if ("; " in p and len(p) > 100) else [p]
            for cand in candidates:
                sig = re.sub(r"[^a-z0-9\u0C80-\u0CFF]+", "", cand.lower())
                if sig and sig in seen_sigs:
                    continue
                if sig:
                    seen_sigs.add(sig)
                statements.append(cand)
        if not statements and norm:
            statements.append(norm)
        return statements[:15]

    def classify_statement(self, statement: str, source_url: str | None = None) -> Dict[str, Any]:
        lower = statement.lower().strip()
        url_lower = (source_url or "").lower()

        # 1. Satire / parody
        if any(m in lower for m in SATIRE_MARKERS) or any(
            d in url_lower for d in ("theonion.com", "babylonbee.com", "thefauxy.com", "fakingnews")
        ):
            return {
                "statement_type": "satire",
                "is_checkable_factual_claim": False,
                "rationale": "Contains explicit satire/parody markers or originates from a satire domain.",
            }

        # 2. Pure question
        if lower.endswith("?") or re.match(r"^(is it true|did |does |will |why |what |how |who |when |where |ಏಕೆ|ನಿಜವೇ)", lower):
            # If a question embeds a specific factual assertion ("Is it true that X did Y?"), flag as question
            return {
                "statement_type": "question",
                "is_checkable_factual_claim": False,
                "rationale": "Interrogative sentence rather than a declarative factual assertion.",
            }

        # 3. Rhetorical / filler / broadcast greeting
        if len(multilingual_service.tokenize(statement)) < 4 or any(
            re.match(pat, lower) for pat in RHETORICAL_PATTERNS
        ):
            return {
                "statement_type": "rhetorical",
                "is_checkable_factual_claim": False,
                "rationale": "Short rhetorical phrase, greeting, or headline stub without a verifiable proposition.",
            }

        # 4. Explicit opinion
        opinion_hits = [m for m in OPINION_MARKERS if m in lower]
        has_numbers = bool(re.search(r"\d", statement))
        if opinion_hits and not has_numbers:
            return {
                "statement_type": "opinion",
                "is_checkable_factual_claim": False,
                "rationale": f"Expresses subjective evaluation or opinion ({', '.join(opinion_hits[:2])}).",
            }

        # 5. Pure future prediction without verifiable factual basis
        pred_hits = [m for m in PREDICTION_MARKERS if m in lower]
        if pred_hits and not any(w in lower for w in ("announced", "allocated", "reported", "confirmed", "passed", "released", "ತಿಳಿಸಿದೆ", "ಘೋಷಿಸಿದೆ")):
            return {
                "statement_type": "prediction",
                "is_checkable_factual_claim": False,
                "rationale": f"Speculative future prediction ({', '.join(pred_hits[:2])}); not yet empirically verifiable.",
            }

        return {
            "statement_type": "factual_claim",
            "is_checkable_factual_claim": True,
            "rationale": "Contains a declarative assertion suitable for evidence verification.",
        }

    def _term_present(self, term: str, norm_text: str, lower_text: str) -> bool:
        if any("\u0C80" <= c <= "\u0CFF" for c in term):
            return term in norm_text
        # Enforce word boundaries for ASCII acronyms/names so 'UN' never matches 'funds'/'Union'
        # and 'WHO'/'ANI'/'PTI' never match inside unrelated English words.
        return bool(re.search(r"(?<![a-z0-9])" + re.escape(term.lower()) + r"(?![a-z0-9])", lower_text))

    def extract_entities(self, text: str) -> Dict[str, Any]:
        norm = multilingual_service.normalize_text(text)
        lower = norm.lower()

        orgs = sorted({o for o in KNOWN_ORGANIZATIONS if self._term_present(o, norm, lower)})
        locs = sorted({loc for loc in KNOWN_LOCATIONS if self._term_present(loc, norm, lower)})
        events = sorted({ev for ev in KNOWN_EVENTS if self._term_present(ev, norm, lower)})

        dates: List[str] = []
        for pat in DATE_PATTERNS:
            for m in re.findall(pat, norm):
                if m not in dates:
                    dates.append(m)

        quantities: List[str] = []
        for m in QUANTITY_PATTERN.findall(norm):
            val = m.strip()
            if val and any(ch.isdigit() for ch in val) and val not in dates and val not in quantities:
                quantities.append(val)

        # Heuristic capitalized proper-noun pairs for people/unnamed entities in English
        people_candidates: List[str] = []
        known_set = {x.lower() for x in (orgs + locs + events)}
        for match in re.findall(r"\b[A-Z][a-z]{2,}\s+[A-Z][a-z]{2,}\b", norm):
            if match.lower() not in known_set and match not in people_candidates:
                people_candidates.append(match)

        quantifiers = sorted(
            {q for q in UNIVERSAL_QUANTIFIERS if re.search(r"(?:\b|^)" + re.escape(q) + r"(?:\b|$)", lower) or (any("\u0C80" <= c <= "\u0CFF" for c in q) and q in norm)}
        )
        negations = sorted(
            {n for n in NEGATION_CUES if re.search(r"(?:\b|^)" + re.escape(n) + r"(?:\b|$)", lower) or (any("\u0C80" <= c <= "\u0CFF" for c in n) and n in norm)}
        )

        return {
            "people": people_candidates[:8],
            "organizations": orgs,
            "locations": locs,
            "dates": dates[:8],
            "quantities": quantities[:10],
            "events": events,
            "universal_quantifiers": quantifiers,
            "negation_cues": negations,
        }

    def _extract_subject_predicate(self, stmt: str, entities: Dict[str, Any]) -> Dict[str, Any]:
        subject = (
            (entities.get("organizations") or [None])[0]
            or (entities.get("people") or [None])[0]
            or (entities.get("locations") or [None])[0]
            or " ".join(stmt.split()[:4])
        )
        m = re.search(
            r"\b(announced|introduced|cancelled|canceled|released|allocated|passed|banned|increased|hiked|rejected|denied|confirmed|launched|presented|reported|ಘೋಷಿಸಿದೆ|ರದ್ದು|ಬಿಡುಗಡೆ|ಮೀಸಲಿಡಲಾಗಿದೆ|ವಿಧಿಸಲಾಗಿದೆ|ನಿರಾಕರಿಸಿದೆ)\b",
            stmt,
            re.IGNORECASE,
        )
        return {
            "subject": subject,
            "predicate_action": m.group(1) if m else None,
            "requires_current_info": any(cue in stmt.lower() for cue in CURRENT_INFO_MARKERS),
        }

    def extract_claims(self, text: str, source_url: str | None = None) -> Dict[str, Any]:
        """Full claim extraction pipeline returning language, deduplicated atomic statements, and entities."""
        lang_info = multilingual_service.detect_language(text)
        statements = self.split_atomic_statements(text)
        extracted: List[Dict[str, Any]] = []
        for idx, stmt in enumerate(statements, start=1):
            cls = self.classify_statement(stmt, source_url=source_url)
            ents = self.extract_entities(stmt)
            sp = self._extract_subject_predicate(stmt, ents)
            extracted.append(
                {
                    "claim_index": idx,
                    "original_text": stmt,
                    "text": stmt,
                    "language": multilingual_service.detect_language(stmt)["code"],
                    "statement_type": cls["statement_type"],
                    "is_checkable": cls["is_checkable_factual_claim"],
                    "classification_rationale": cls["rationale"],
                    "subject": sp["subject"],
                    "predicate_action": sp["predicate_action"],
                    "requires_current_info": sp["requires_current_info"],
                    "entities": ents,
                }
            )

        checkable_count = sum(1 for c in extracted if c["is_checkable"])
        return {
            "input_text": multilingual_service.normalize_text(text),
            "detected_language": lang_info,
            "total_statements": len(extracted),
            "checkable_claims_count": checkable_count,
            "claims": extracted,
        }


claim_service = ClaimService()
