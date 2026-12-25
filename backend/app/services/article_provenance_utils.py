"""
TruthLens 2.5 Shared Article, Claim & Provenance Utilities
----------------------------------------------------------
Extracted cleanly from retired standalone Narrative Evolution module so Information DNA,
Strict Database-Only Verification, Live News Processing, and Community Signal share
zero-duplication, thoroughly tested provenance helpers without any Narrative dependency.
"""

from __future__ import annotations

import hashlib
import json
import re
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Set, Tuple
from urllib.parse import urlparse

from ..db.database import TruthLensDatabase, db
from .claim_service import claim_service
from .evidence_retrieval_service import evidence_retrieval_service
from .multilingual_service import multilingual_service

MAX_ARTICLES_PER_TRACE = 25

WIRE_AGENCIES: Dict[str, Tuple[str, ...]] = {
    "PTI": ("press trust of india", "(pti)", "pti news", "pti report", "pti/", "— pti", "- pti", "ಪಿಟಿಐ"),
    "ANI": ("asian news international", "(ani)", "ani news", "ani report", "— ani", "- ani", "ಎಎನ್‌ಐ"),
    "Reuters": ("reuters", "(reuters)", "ರಾಯಿಟರ್ಸ್"),
    "AFP": ("agence france-presse", "(afp)", "afp news"),
    "AP": ("associated press", "(ap)", "ap news"),
    "IANS": ("indo-asian news service", "(ians)", "ians"),
    "UNI": ("united news of india", "(uni)"),
    "PIB": ("press information bureau", "pib release", "pib press release", "(pib)", "ಪಿಐಬಿ"),
}

CORRECTION_MARKERS = (
    "correction:", "corrected:", "editor's note", "editors' note", "updated:",
    "revised figure", "revised estimate", "clarification:", "clarified that",
    "previously reported", "earlier reported", "retracted", "amended to",
    "ತಿದ್ದುಪಡಿ", "ಪರಿಷ್ಕೃತ", "ಸ್ಪಷ್ಟನೆ", "ಈ ಹಿಂದೆ ವರದಿಯಾಗಿದ್ದ",
)

HEDGE_MARKERS = (
    "reportedly", "allegedly", "unconfirmed", "sources say", "according to sources",
    "estimated", "preliminary", "approximately", "around", "nearly", "expected to",
    "ಎಂದು ಮೂಲಗಳು", "ಅಂದಾಜಿಸಲಾಗಿದೆ", "ಪ್ರಾಥಮಿಕ", "ಸುಮಾರು",
)

OFFICIAL_DOC_PATTERNS = [
    r"(?:official\s+(?:order|notification|circular|gazette|report|press\s+release|statement|bulletin|judgment|affidavit))",
    r"(?:ministry\s+of\s+[A-Za-z\s]{3,35}(?:release|report|notification|data))",
    r"(?:supreme\s+court\s+(?:order|judgment|ruling))",
    r"(?:rbi\s+(?:circular|bulletin|report|release))",
    r"(?:budget\s+(?:document|speech|estimate|20\d{2}(?:-\d{2})?))",
    r"(?:pib\s+(?:press\s+release|fact\s+check|notification))",
    r"(?:ಸರ್ಕಾರಿ\s+ಆದೇಶ|ಅಧಿಕೃತ\s+ಪ್ರಕಟಣೆ|ಅಧಿಸೂಚನೆ|ಸುಪ್ರೀಂ\s+ಕೋರ್ಟ್\s+ಆದೇಶ)",
]

GENERIC_EVENT_TOKENS = {
    "the", "and", "for", "with", "that", "this", "from", "have", "has", "was", "were",
    "are", "not", "but", "they", "their", "been", "will", "would", "could", "should",
    "said", "says", "reported", "report", "news", "today", "yesterday", "according",
    "officials", "government", "state", "india", "indian", "announced", "released",
    "new", "year", "month", "day", "also", "more", "after", "over", "into", "about",
    "ಮತ್ತು", "ಎಂದು", "ಇದು", "ಆದರೆ", "ಸರ್ಕಾರ", "ವರದಿ", "ತಿಳಿಸಿದೆ", "ಘೋಷಿಸಿದೆ",
}

UNIT_NORMALIZATION: Dict[str, Tuple[str, float]] = {
    "lakh crore": ("scale_value", 1e12),
    "ಲಕ್ಷ ಕೋಟಿ": ("scale_value", 1e12),
    "crore": ("scale_value", 1e7),
    "crores": ("scale_value", 1e7),
    "ಕೋಟಿ": ("scale_value", 1e7),
    "lakh": ("scale_value", 1e5),
    "lakhs": ("scale_value", 1e5),
    "ಲಕ್ಷ": ("scale_value", 1e5),
    "billion": ("scale_value", 1e9),
    "million": ("scale_value", 1e6),
    "thousand": ("scale_value", 1e3),
    "%": ("percentage", 1.0),
    "percent": ("percentage", 1.0),
    "per cent": ("percentage", 1.0),
    "ಶೇಕಡಾ": ("percentage", 1.0),
    "km": ("distance_km", 1.0),
    "kilometers": ("distance_km", 1.0),
    "kilometres": ("distance_km", 1.0),
    "ಕಿಮೀ": ("distance_km", 1.0),
    "meters": ("distance_km", 0.001),
    "metres": ("distance_km", 0.001),
    "miles": ("distance_km", 1.60934),
    "tmc": ("volume_tmc", 1.0),
    "people": ("count", 1.0),
    "deaths": ("count", 1.0),
    "dead": ("count", 1.0),
    "killed": ("count", 1.0),
    "casualties": ("count", 1.0),
    "injured": ("count", 1.0),
    "families": ("count", 1.0),
    "taluks": ("count", 1.0),
    "districts": ("count", 1.0),
    "ಜನರು": ("count", 1.0),
    "ಸಾವು": ("count", 1.0),
    "ತಾಲೂಕು": ("count", 1.0),
}

PERIOD_PATTERNS = [
    r"\bFY\s*20\d{2}(?:-\d{2,4})?\b",
    r"\bQ[1-4]\s*20\d{2}\b",
    r"\b(?:first|second|third|fourth)\s+quarter(?:\s+of\s+20\d{2})?\b",
    r"\b(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|Jul(?:y)?|Aug(?:ust)?|Sep(?:tember)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)\s+20\d{2}\b",
    r"\b20\d{2}-\d{2}\b",
    r"\b(?:first\s+\d+\s+hours|initial\s+24\s+hours|as\s+of\s+[A-Za-z]+\s+\d{1,2}|cumulative|year-to-date|annual|monthly|weekly)\b",
    r"\b(?:20\d{2})\b",
]


def parse_iso_dt(raw: Optional[str]) -> Optional[datetime]:
    if not raw or not isinstance(raw, str):
        return None
    s = raw.strip()
    if not s:
        return None
    try:
        dt = datetime.fromisoformat(s.replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc)
    except Exception:
        pass
    m = re.search(r"(\d{4}-\d{2}-\d{2})", s)
    if m:
        try:
            return datetime.fromisoformat(m.group(1)).replace(tzinfo=timezone.utc)
        except Exception:
            pass
    return None


def canonical_url(url: Optional[str]) -> Optional[str]:
    if not url:
        return None
    try:
        parsed = urlparse(url.strip())
        if not parsed.scheme or not parsed.netloc:
            return url.strip()
        host = parsed.netloc.lower().removeprefix("www.")
        path = parsed.path.rstrip("/")
        return f"{parsed.scheme.lower()}://{host}{path}"
    except Exception:
        return url.strip()


def extract_domain(url: Optional[str]) -> Optional[str]:
    if not url:
        return None
    try:
        host = urlparse(url.strip()).netloc.lower().removeprefix("www.")
        return host or None
    except Exception:
        return None


def substantive_tokens(text: str) -> Set[str]:
    expanded, _ = multilingual_service.expand_cross_lingual_terms(text or "")
    return {t for t in expanded if len(t) >= 3 and t not in GENERIC_EVENT_TOKENS}


def shingles(text: str, k: int = 4) -> Set[str]:
    norm = re.sub(r"[^a-z0-9\u0C80-\u0CFF\s]+", " ", (text or "").lower())
    words = [w for w in norm.split() if len(w) >= 2]
    if len(words) < k:
        return set(words)
    return {" ".join(words[i : i + k]) for i in range(len(words) - k + 1)}


def jaccard(a: Set[str], b: Set[str]) -> float:
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)


def extract_quotes(text: str) -> List[str]:
    quotes = re.findall(r'["“]([^"”]{15,240})["”]', text or "")
    seen: Set[str] = set()
    out: List[str] = []
    for q in quotes:
        cleaned = multilingual_service.normalize_text(q)
        key = cleaned.lower()
        if cleaned and key not in seen:
            seen.add(key)
            out.append(cleaned)
    return out[:10]


def extract_citations_and_docs(text: str) -> Dict[str, Any]:
    urls = sorted(set(re.findall(r"https?://[^\s)\]>\"']+", text or "")))
    doc_refs: List[str] = []
    for pat in OFFICIAL_DOC_PATTERNS:
        for m in re.findall(pat, text or "", flags=re.IGNORECASE):
            cleaned = multilingual_service.normalize_text(m)
            if cleaned and cleaned.lower() not in {d.lower() for d in doc_refs}:
                doc_refs.append(cleaned)
    attributed_sources: List[str] = []
    for m in re.findall(
        r"(?:according to|cited by|citing|as reported by|quoted by|confirmed by|per)\s+(?:the\s+)?([A-Z][A-Za-z0-9\s&-]{2,40})",
        text or "",
        flags=re.IGNORECASE,
    ):
        cand = m.strip(" .,;:")
        if cand and cand[0].isupper() and cand.lower() not in {a.lower() for a in attributed_sources}:
            attributed_sources.append(cand)
    return {
        "inline_urls": urls[:10],
        "official_documents": doc_refs[:10],
        "attributed_sources": attributed_sources[:10],
    }


def detect_agency(text: str, publisher: str) -> Optional[str]:
    combined = f"{publisher or ''} {text or ''}".lower()
    for agency, cues in WIRE_AGENCIES.items():
        if any(c in combined for c in cues):
            return agency
    return None


def parse_quantity(sentence: str) -> Optional[Dict[str, Any]]:
    norm = multilingual_service.normalize_text(sentence)
    pattern = re.compile(
        r"(?P<curr>Rs\.?|INR|₹|\$|USD|EUR|€)?\s*"
        r"(?P<num>\d+(?:,\d+)*(?:\.\d+)?)\s*"
        r"(?P<unit>lakh\s+crore|ಲಕ್ಷ\s+ಕೋಟಿ|crores?|ಕೋಟಿ|lakhs?|ಲಕ್ಷ|billion|million|thousand|per\s*cent|percent|%|ಶೇಕಡಾ|km|kilometers|kilometres|ಕಿಮೀ|meters|metres|miles|TMC|people|deaths|dead|killed|casualties|injured|families|taluks|districts|ಜನರು|ಸಾವು|ತಾಲೂಕು)?",
        re.IGNORECASE,
    )
    best = None
    for m in pattern.finditer(norm):
        raw_num = m.group("num")
        try:
            val = float(raw_num.replace(",", ""))
        except ValueError:
            continue
        unit_raw = re.sub(r"\s+", " ", (m.group("unit") or "").strip().lower())
        curr_raw = (m.group("curr") or "").strip().upper()
        if 1900 <= val <= 2099 and "." not in raw_num and not unit_raw and not curr_raw:
            continue
        currency = None
        if curr_raw in ("RS", "RS.", "INR", "₹"):
            currency = "INR"
        elif curr_raw in ("$", "USD"):
            currency = "USD"
        elif curr_raw in ("€", "EUR"):
            currency = "EUR"

        dim = "raw_number"
        norm_val = val
        if unit_raw in UNIT_NORMALIZATION:
            dim, mult = UNIT_NORMALIZATION[unit_raw]
            norm_val = val * mult
        elif currency:
            dim = "scale_value"
            norm_val = val

        candidate = {
            "raw_match": m.group(0).strip(),
            "value": val,
            "unit": unit_raw or (currency or "count"),
            "currency": currency,
            "dimension": f"{currency}_{dim}" if (currency and dim == "scale_value") else dim,
            "normalized_value": round(norm_val, 4),
        }
        if best is None or (unit_raw or currency):
            best = candidate
            if unit_raw or currency:
                break
    return best


def extract_reporting_period(sentence: str) -> Optional[str]:
    norm = multilingual_service.normalize_text(sentence)
    found: List[str] = []
    for pat in PERIOD_PATTERNS:
        for m in re.findall(pat, norm, flags=re.IGNORECASE):
            val = m.strip()
            if val and val.lower() not in {f.lower() for f in found}:
                found.append(val)
    if not found:
        return None
    specific = [f for f in found if not re.fullmatch(r"20\d{2}", f)]
    return specific[0] if specific else found[0]


def article_canonical_entities(art: Dict[str, Any]) -> Set[str]:
    ents = art.get("entities") or {}
    canon: Set[str] = set()
    for k in ("organizations", "locations", "events", "people"):
        for item in ents.get(k, []):
            low = item.lower()
            if low not in ("india", "government", "state government", "ಸರ್ಕಾರ", "ಭಾರತ"):
                canon.add(low)
    _, cl_map = multilingual_service.expand_cross_lingual_terms(f"{art.get('title', '')} {art.get('raw_text', '')}")
    for _, targets in cl_map.items():
        for t in targets:
            if t in (
                "karnataka", "bengaluru", "cauvery", "wayanad", "neet", "chandrayaan",
                "isro", "ayodhya", "tamil nadu", "supreme court", "gst", "budget",
                "drought", "landslide", "water crisis", "loan waiver", "guarantee",
                "metro", "rbi", "flood", "earthquake",
            ):
                canon.add(t)
    return canon


def ingest_article_inputs(
    database: TruthLensDatabase,
    urls: Optional[List[str]] = None,
    live_news_ids: Optional[List[str]] = None,
    articles: Optional[List[Dict[str, Any]]] = None,
) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    """Bounded, SSRF-safe normalization of URLs, live_news_items IDs, and pasted articles."""
    now_iso = datetime.now(timezone.utc).isoformat()
    ingested: List[Dict[str, Any]] = []
    warnings: List[Dict[str, Any]] = []
    seen_canon_urls: Dict[str, str] = {}
    seen_text_sigs: List[Tuple[str, Set[str]]] = []

    def _append_article(raw: Dict[str, Any]) -> None:
        if len(ingested) >= MAX_ARTICLES_PER_TRACE:
            warnings.append({"type": "capacity_limit", "detail": f"Bounded ingestion capped at {MAX_ARTICLES_PER_TRACE} articles."})
            return
        text = multilingual_service.normalize_text(raw.get("text") or raw.get("raw_text") or "")
        title = multilingual_service.normalize_text(raw.get("title") or "")
        if not text and not title:
            warnings.append({"type": "empty_article", "detail": "Skipped empty article input."})
            return
        full_text = text or title
        title = title or (full_text[:110] + ("..." if len(full_text) > 110 else ""))
        src_url = (raw.get("source_url") or raw.get("url") or "").strip() or None
        c_url = canonical_url(src_url)
        pub = (raw.get("publisher") or "").strip() or (extract_domain(src_url) or "Submitted Source")

        det_lang = multilingual_service.detect_language(f"{title} {full_text}")
        lang = raw.get("language") or det_lang["code"]
        if lang == "auto":
            lang = det_lang["code"]

        pub_at = raw.get("published_at")
        upd_at = raw.get("updated_at")
        ret_at = raw.get("retrieved_at") or now_iso
        if pub_at and upd_at and pub_at != upd_at:
            ts_prov = "published_and_updated"
        elif pub_at:
            ts_prov = "original_published"
        else:
            ts_prov = "retrieval_only"

        art_id = f"ART-{len(ingested) + 1:02d}-{uuid.uuid4().hex[:6].upper()}"
        citations_info = extract_citations_and_docs(full_text)
        quotes = extract_quotes(full_text)
        agency = raw.get("agency_attribution") or detect_agency(full_text, pub)
        source_type = raw.get("source_type") or (
            "official_document"
            if any(k in pub.lower() for k in ("pib", "ministry", "government", "rbi", "isro", "supreme court", "official"))
            else ("wire_report" if agency and agency.lower() in pub.lower() else "news_article")
        )

        is_duplicate = False
        duplicate_of = None
        toks = substantive_tokens(f"{title} {full_text}")
        if c_url and c_url in seen_canon_urls:
            is_duplicate = True
            duplicate_of = seen_canon_urls[c_url]
        else:
            for prev_id, prev_toks in seen_text_sigs:
                if len(toks) >= 5 and jaccard(toks, prev_toks) >= 0.88:
                    is_duplicate = True
                    duplicate_of = prev_id
                    break

        if c_url and c_url not in seen_canon_urls:
            seen_canon_urls[c_url] = art_id
        seen_text_sigs.append((art_id, toks))

        has_correction = bool(
            (pub_at and upd_at and pub_at != upd_at)
            or any(m in f"{title} {full_text}".lower() for m in CORRECTION_MARKERS)
        )

        ingested.append(
            {
                "id": art_id,
                "live_news_id": raw.get("live_news_id"),
                "title": title,
                "publisher": pub,
                "source_url": src_url,
                "canonical_url": c_url,
                "language": lang,
                "language_detected": det_lang,
                "raw_text": full_text,
                "published_at": pub_at,
                "updated_at": upd_at,
                "retrieved_at": ret_at,
                "timestamp_provenance": ts_prov,
                "source_type": source_type,
                "agency_attribution": agency,
                "citations": citations_info,
                "quotes": quotes,
                "has_correction_or_update": has_correction,
                "is_duplicate": is_duplicate,
                "duplicate_of": duplicate_of,
                "entities": claim_service.extract_entities(f"{title}. {full_text}"),
            }
        )

    # 1. Existing live_news_items from DB
    if live_news_ids:
        with database.connection() as conn:
            for nid in live_news_ids:
                row = conn.execute("SELECT * FROM live_news_items WHERE id = ?", (nid,)).fetchone()
                if not row:
                    warnings.append({"type": "live_news_not_found", "live_news_id": nid, "detail": f"News item {nid} not found in database."})
                    continue
                item = dict(row)
                _append_article(
                    {
                        "live_news_id": item["id"],
                        "title": item["title"],
                        "publisher": item["publisher"],
                        "text": f"{item['title']}. {item['summary']}",
                        "source_url": item["source_url"],
                        "published_at": item.get("published_at"),
                        "retrieved_at": item.get("retrieved_at"),
                        "language": item.get("language"),
                        "source_type": "fact_check" if item.get("source_category") == "independent_fact_check" else (
                            "official_document" if item.get("source_category") == "official_government" else "news_article"
                        ),
                    }
                )

    # 2. Public URLs via SSRF-protected fetcher
    for u in (urls or []):
        u_clean = (u or "").strip()
        if not u_clean:
            continue
        fetched = evidence_retrieval_service.fetch_external_article(u_clean)
        if not fetched.get("available"):
            warnings.append({"type": "url_fetch_unavailable", "url": u_clean, "detail": fetched.get("reason", "Unable to retrieve external article safely.")})
            continue
        _append_article(
            {
                "title": fetched.get("title") or u_clean,
                "publisher": extract_domain(fetched.get("url") or u_clean) or "Web Source",
                "text": fetched.get("extracted_text") or "",
                "source_url": fetched.get("url") or u_clean,
                "published_at": fetched.get("published_at"),
                "retrieved_at": now_iso,
            }
        )

    # 3. Directly supplied articles
    for art in (articles or []):
        _append_article(art)

    return ingested, warnings


def extract_structured_claims(articles: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    all_claims: List[Dict[str, Any]] = []
    for art in articles:
        extracted = claim_service.extract_claims(art["raw_text"], source_url=art.get("source_url"))
        art_claims: List[Dict[str, Any]] = []
        for c in extracted["claims"]:
            if not c["is_checkable"]:
                continue
            sent = c["original_text"]
            qty = parse_quantity(sent)
            period = extract_reporting_period(sent)
            ents = c["entities"]
            cid = f"CLM-{len(all_claims) + 1:03d}-{uuid.uuid4().hex[:5].upper()}"
            rec = {
                "id": cid,
                "article_id": art["id"],
                "event_id": art.get("event_id"),
                "publisher": art["publisher"],
                "source_url": art.get("source_url"),
                "published_at": art.get("published_at"),
                "updated_at": art.get("updated_at"),
                "retrieved_at": art["retrieved_at"],
                "subject": c.get("subject"),
                "predicate": c.get("predicate_action"),
                "object_text": sent[:180],
                "quantity_value": qty["value"] if qty else None,
                "quantity_unit": qty["unit"] if qty else None,
                "quantity_dimension": qty["dimension"] if qty else None,
                "quantity_raw": qty["raw_match"] if qty else None,
                "normalized_value": qty["normalized_value"] if qty else None,
                "claim_date": (ents.get("dates") or [None])[0],
                "reporting_period": period,
                "location": (ents.get("locations") or [None])[0],
                "entities": ents,
                "modality": "official_correction" if any(m in sent.lower() for m in CORRECTION_MARKERS) else (
                    "uncertain_hedged" if any(m in sent.lower() for m in HEDGE_MARKERS) else "asserted"
                ),
                "original_sentence": sent,
                "language": c["language"],
                "evolution_status": "unverified",
                "verification_verdict": None,
            }
            art_claims.append(rec)
            all_claims.append(rec)
        art["claim_ids"] = [c["id"] for c in art_claims]
    return all_claims


def persist_dna_trace(database: TruthLensDatabase, payload: Dict[str, Any]) -> None:
    """Persist Information DNA trace into the existing preserved provenance tables (zero destructive migration)."""
    inv_id = payload["id"]
    now_iso = payload["updated_at"]
    with database.connection() as conn:
        conn.execute(
            """
            INSERT INTO narrative_investigations (
                id, user_id, mode, title, event_description, status,
                summary_json, full_payload_json, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(id) DO UPDATE SET
                status=excluded.status,
                summary_json=excluded.summary_json,
                full_payload_json=excluded.full_payload_json,
                updated_at=excluded.updated_at
            """,
            (
                inv_id,
                payload.get("user_id"),
                payload.get("mode", "information_dna"),
                payload["title"],
                payload.get("event_description", ""),
                payload["status"],
                json.dumps(payload["summary"], ensure_ascii=False),
                json.dumps(payload, ensure_ascii=False),
                payload["created_at"],
                now_iso,
            ),
        )
        for tbl in ("narrative_timeline_events", "narrative_relationships", "narrative_claims", "narrative_articles", "narrative_events"):
            conn.execute(f"DELETE FROM {tbl} WHERE investigation_id = ?", (inv_id,))

        for a in payload.get("articles", []):
            conn.execute(
                """
                INSERT INTO narrative_articles (
                    id, investigation_id, event_id, live_news_id, title, publisher,
                    source_url, canonical_url, language, raw_text, published_at,
                    updated_at, retrieved_at, timestamp_provenance, source_type,
                    agency_attribution, citations_json, quotes_json
                ) VALUES (?, ?, NULL, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    f"{inv_id}:{a['id']}",
                    inv_id,
                    a.get("live_news_id"),
                    a["title"],
                    a["publisher"],
                    a.get("source_url"),
                    a.get("canonical_url"),
                    a["language"],
                    a["raw_text"],
                    a.get("published_at"),
                    a.get("updated_at"),
                    a["retrieved_at"],
                    a["timestamp_provenance"],
                    a["source_type"],
                    a.get("agency_attribution"),
                    json.dumps(a["citations"], ensure_ascii=False),
                    json.dumps(a["quotes"], ensure_ascii=False),
                ),
            )

        for c in payload.get("claims", []):
            conn.execute(
                """
                INSERT INTO narrative_claims (
                    id, investigation_id, article_id, event_id, subject, predicate,
                    object_text, quantity_value, quantity_unit, normalized_value,
                    claim_date, reporting_period, location, entities_json, modality,
                    original_sentence, language, evolution_status, verification_verdict
                ) VALUES (?, ?, ?, NULL, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    f"{inv_id}:{c['id']}",
                    inv_id,
                    f"{inv_id}:{c['article_id']}",
                    c.get("subject"),
                    c.get("predicate"),
                    c.get("object_text"),
                    c.get("quantity_value"),
                    c.get("quantity_unit"),
                    c.get("normalized_value"),
                    c.get("claim_date"),
                    c.get("reporting_period"),
                    c.get("location"),
                    json.dumps(c["entities"], ensure_ascii=False),
                    c["modality"],
                    c["original_sentence"],
                    c["language"],
                    c["evolution_status"],
                    c.get("verification_verdict"),
                ),
            )

        for r in payload.get("source_dependencies", []):
            conn.execute(
                """
                INSERT INTO narrative_relationships (
                    id, investigation_id, relation_domain, source_node_id, target_node_id,
                    relationship_type, explanation, evidence_json, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    f"{inv_id}:{r['id']}",
                    inv_id,
                    r.get("relation_domain", "source_dependency"),
                    r["source_node_id"],
                    r["target_node_id"],
                    r["relationship_type"],
                    r["explanation"],
                    json.dumps(r.get("evidence", {}), ensure_ascii=False),
                    now_iso,
                ),
            )

        for tl in payload.get("timeline", []):
            conn.execute(
                """
                INSERT INTO narrative_timeline_events (
                    id, investigation_id, event_type, timestamp_value, timestamp_type,
                    source_article_id, source_url, publisher, language, summary, details_json
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    f"{inv_id}:{tl['id']}",
                    inv_id,
                    tl["event_type"],
                    tl.get("timestamp_value"),
                    tl["timestamp_type"],
                    f"{inv_id}:{tl['source_article_id']}" if tl.get("source_article_id") else None,
                    tl.get("source_url"),
                    tl.get("publisher"),
                    tl.get("language"),
                    tl["summary"],
                    json.dumps(tl.get("details", {}), ensure_ascii=False),
                ),
            )

    database.log_audit(
        "information_dna_saved",
        "information_dna",
        resource_id=inv_id,
        actor_id=payload.get("user_id"),
        details={"articles": len(payload.get("articles", []))},
    )


def load_dna_trace(database: TruthLensDatabase, inv_id: str, requester_id: Optional[str] = None) -> Optional[Dict[str, Any]]:
    with database.connection() as conn:
        row = conn.execute(
            "SELECT full_payload_json, user_id FROM narrative_investigations WHERE id = ? AND mode = 'information_dna'",
            (inv_id,),
        ).fetchone()
    if not row:
        return None
    payload = json.loads(row["full_payload_json"])
    owner = payload.get("user_id")
    if owner is not None and owner != requester_id:
        raise PermissionError("You do not have permission to access this private provenance investigation.")
    return payload


def list_dna_traces(
    database: TruthLensDatabase,
    requester_id: Optional[str] = None,
    page: int = 1,
    page_size: int = 20,
) -> Dict[str, Any]:
    page = max(1, page)
    page_size = max(1, min(100, page_size))
    offset = (page - 1) * page_size
    if requester_id:
        where_sql = "WHERE mode = 'information_dna' AND (user_id = ? OR user_id IS NULL)"
        params: List[Any] = [requester_id]
    else:
        where_sql = "WHERE mode = 'information_dna' AND user_id IS NULL"
        params = []
    with database.connection() as conn:
        total = conn.execute(f"SELECT COUNT(*) AS c FROM narrative_investigations {where_sql}", tuple(params)).fetchone()["c"]
        rows = conn.execute(
            f"""
            SELECT id, user_id, mode, title, event_description, status, summary_json, created_at, updated_at
            FROM narrative_investigations {where_sql}
            ORDER BY created_at DESC LIMIT ? OFFSET ?
            """,
            tuple(params + [page_size, offset]),
        ).fetchall()
    items = []
    for r in rows:
        d = dict(r)
        d["summary"] = json.loads(d.pop("summary_json", "{}"))
        items.append(d)
    return {"items": items, "total": int(total), "page": page, "page_size": page_size}
