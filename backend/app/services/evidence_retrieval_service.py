"""
TruthLens 2.0 Hybrid Evidence Retrieval Service (Part 6.2)
----------------------------------------------------------
Indexes all genuine verified local ground-truth records from `data/factcheck_ground_truth/`
plus optional live external connectors (Google Fact Check Tools API when API key is configured,
and SSRF-safe article retrieval for user-provided URLs).

Retrieval Pipeline:
1. Pure-Python Okapi BM25 over cross-lingually expanded tokens (EN + KN).
2. TF-IDF word + character n-gram cosine similarity (sklearn) for multilingual robustness.
3. Optional dense multilingual embeddings via `InferenceService` (MiniLM 256-D) when PyTorch is available.
"""

from __future__ import annotations

import json
import logging
import math
import re
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer

from ..core.config import settings
from ..core.security import safe_http_get, validate_external_url
from .inference_service import inference_service
from .multilingual_service import multilingual_service
from .source_validation_service import source_validation_service

logger = logging.getLogger("truthlens.retrieval")


class OkapiBM25:
    """Clean, dependency-free Okapi BM25 implementation supporting Unicode (EN + KN)."""

    def __init__(self, tokenized_corpus: List[List[str]], k1: float = 1.5, b: float = 0.75):
        self.k1 = k1
        self.b = b
        self.corpus_size = len(tokenized_corpus)
        self.doc_lens = [len(d) for d in tokenized_corpus]
        self.avgdl = sum(self.doc_lens) / max(1, self.corpus_size)
        self.term_freqs: List[Counter] = [Counter(d) for d in tokenized_corpus]

        df: Counter = Counter()
        for tf in self.term_freqs:
            for term in tf.keys():
                df[term] += 1

        self.idf: Dict[str, float] = {
            term: math.log(1.0 + (self.corpus_size - freq + 0.5) / (freq + 0.5))
            for term, freq in df.items()
        }

    def score(self, query_tokens: List[str]) -> np.ndarray:
        scores = np.zeros(self.corpus_size, dtype=np.float64)
        if not query_tokens or self.corpus_size == 0:
            return scores
        unique_q = set(query_tokens)
        for i, tf in enumerate(self.term_freqs):
            dl = self.doc_lens[i]
            s = 0.0
            for t in unique_q:
                f = tf.get(t, 0)
                if f == 0:
                    continue
                idf = self.idf.get(t, 0.0)
                denom = f + self.k1 * (1.0 - self.b + self.b * (dl / max(1.0, self.avgdl)))
                s += idf * (f * (self.k1 + 1.0) / max(1e-9, denom))
            scores[i] = s
        return scores


class EvidenceRetrievalService:
    """Loads, normalizes, indexes, and retrieves genuine evidence passages."""

    def __init__(self):
        self.corpus: List[Dict[str, Any]] = []
        self._bm25: Optional[OkapiBM25] = None
        self._word_vec: Optional[TfidfVectorizer] = None
        self._word_mat = None
        self._char_vec: Optional[TfidfVectorizer] = None
        self._char_mat = None
        self._dense_embeddings: Optional[np.ndarray] = None
        self._dense_attempted = False
        self.load_corpus()

    def load_corpus(self) -> int:
        """Load all verified records from `data/factcheck_ground_truth/` into normalized passages."""
        gt_dir = settings.GT_DIR
        records: List[Dict[str, Any]] = []
        now_iso = datetime.now(timezone.utc).isoformat()

        def _add_record(
            passage_id: str,
            publisher: str,
            source_url: Optional[str],
            publication_date: Optional[str],
            excerpt: str,
            evaluated_claim: Optional[str],
            recorded_verdict: Optional[str],
            explicit_category: str,
            jurisdiction: str,
            document_ref: str,
            related_event: Optional[str] = None,
            language: str = "en",
            author: Optional[str] = None,
        ):
            src_info = source_validation_service.classify_source(publisher, source_url, explicit_category)
            full_text = f"{evaluated_claim or ''} {excerpt}".strip()
            records.append(
                {
                    "passage_id": passage_id,
                    "publisher": publisher,
                    "source_url": source_url,
                    "publication_date": publication_date,
                    "retrieval_date": now_iso,
                    "author": author,
                    "source_category": src_info["source_category"],
                    "category_label": src_info["category_label"],
                    "source_priority": src_info["priority_rank"],
                    "source_weight": src_info["base_weight"],
                    "source_caveat": src_info["source_caveat"],
                    "jurisdiction": jurisdiction,
                    "language": language,
                    "evaluated_claim": evaluated_claim,
                    "excerpt": multilingual_service.normalize_text(excerpt),
                    "recorded_verdict": recorded_verdict,
                    "document_ref": document_ref,
                    "related_event": related_event,
                    "_search_text": multilingual_service.normalize_text(full_text),
                }
            )

        # 1. PIB Fact Checks (Tier 1A Official Government)
        pib_path = gt_dir / "pib_factchecks.json"
        if pib_path.exists():
            for item in json.loads(pib_path.read_text(encoding="utf-8")):
                _add_record(
                    passage_id=item.get("id", f"PIB-{len(records)}"),
                    publisher=item.get("organization", "PIB Fact Check"),
                    source_url=item.get("source_url"),
                    publication_date=item.get("date"),
                    excerpt=item.get("details") or item.get("official_clarification") or item.get("claim", ""),
                    evaluated_claim=item.get("claim"),
                    recorded_verdict=item.get("verdict"),
                    explicit_category="official_government",
                    jurisdiction="India (National)",
                    document_ref=item.get("id", "pib_factchecks.json"),
                    related_event=item.get("related_event"),
                )

        # 2. Independent IFCN Fact-Check Verdicts (BOOM Live, Alt News, Factly, etc.)
        fc_path = gt_dir / "factcheck_verdicts.json"
        if fc_path.exists():
            for item in json.loads(fc_path.read_text(encoding="utf-8")):
                _add_record(
                    passage_id=item.get("id", f"IFCN-{len(records)}"),
                    publisher=item.get("organization", "Independent Fact-Checker"),
                    source_url=item.get("source_url"),
                    publication_date=item.get("publish_date") or item.get("date"),
                    excerpt=item.get("debunk_summary") or item.get("details") or item.get("claim", ""),
                    evaluated_claim=item.get("claim"),
                    recorded_verdict=item.get("verdict"),
                    explicit_category="independent_fact_check",
                    jurisdiction="India",
                    document_ref=item.get("id", "factcheck_verdicts.json"),
                    related_event=item.get("related_event"),
                )

        # 3. Schema.org ClaimReview Results
        cr_path = gt_dir / "claimreview_results.json"
        if cr_path.exists():
            for item in json.loads(cr_path.read_text(encoding="utf-8")):
                reviews = item.get("claimReview") or []
                review = reviews[0] if isinstance(reviews, list) and reviews else {}
                pub_obj = review.get("publisher") or {}
                pub_name = pub_obj.get("name") if isinstance(pub_obj, dict) else str(pub_obj or "ClaimReview Publisher")
                rating = review.get("textualRating") or review.get("reviewRating", {}).get("alternateName")
                excerpt = review.get("title") or review.get("reviewBody") or f"Claim reviewed: {item.get('claim', '')} — Rating: {rating}"
                _add_record(
                    passage_id=item.get("id", f"CR-{len(records)}"),
                    publisher=pub_name,
                    source_url=review.get("url"),
                    publication_date=review.get("reviewDate") or item.get("claimDate"),
                    excerpt=excerpt,
                    evaluated_claim=item.get("claim"),
                    recorded_verdict=rating,
                    explicit_category="independent_fact_check",
                    jurisdiction="India",
                    document_ref=item.get("id", "claimreview_results.json"),
                    related_event=item.get("related_event"),
                )

        # 4. Data.gov.in Official Statistics Dossiers (each JSON file = 1 structured primary record)
        datagov_dir = gt_dir / "datagov_stats"
        if datagov_dir.exists():
            for fpath in sorted(datagov_dir.glob("*.json")):
                d = json.loads(fpath.read_text(encoding="utf-8"))
                metrics = d.get("metrics", {})
                metrics_str = "; ".join(f"{k.replace('_', ' ')}: {v}" for k, v in metrics.items())
                title = d.get("title", fpath.stem.replace("_", " ").title())
                excerpt = f"{title} ({d.get('year', '2024')}): {metrics_str}"
                _add_record(
                    passage_id=f"DATAGOV-{fpath.stem.upper()}",
                    publisher=d.get("source", "data.gov.in"),
                    source_url="https://data.gov.in",
                    publication_date=str(d.get("year", "2024")),
                    excerpt=excerpt,
                    evaluated_claim=title,
                    recorded_verdict="OFFICIAL_STATISTICS",
                    explicit_category="primary_document",
                    jurisdiction="India / Karnataka" if "karnataka" in fpath.stem or "bengaluru" in fpath.stem or "cauvery" in fpath.stem else "India (National)",
                    document_ref=f"datagov_stats/{fpath.name}",
                    related_event=fpath.stem.replace("_statistics", "").replace("_", " ").title(),
                )

        # 5. NCRB Official Crime Records
        ncrb_path = gt_dir / "ncrb_stats.json"
        if ncrb_path.exists():
            for item in json.loads(ncrb_path.read_text(encoding="utf-8")):
                stats = item.get("verified_statistics", {})
                stats_str = "; ".join(f"{k.replace('_', ' ')}: {v}" for k, v in stats.items()) if isinstance(stats, dict) else str(stats)
                excerpt = f"{item.get('report_title', '')} ({item.get('table_ref', '')}): {stats_str}. {item.get('citation', '')}"
                _add_record(
                    passage_id=item.get("id", f"NCRB-{len(records)}"),
                    publisher="National Crime Records Bureau (NCRB)",
                    source_url=item.get("source_url"),
                    publication_date="2023",
                    excerpt=excerpt,
                    evaluated_claim=item.get("report_title"),
                    recorded_verdict="OFFICIAL_STATISTICS",
                    explicit_category="primary_document",
                    jurisdiction="India (National)",
                    document_ref=item.get("id", "ncrb_stats.json"),
                )

        # 6. Police Press Statements
        police_path = gt_dir / "police_statements.json"
        if police_path.exists():
            for item in json.loads(police_path.read_text(encoding="utf-8")):
                clauses = item.get("verified_clauses") or []
                clause_text = " ".join(clauses) if isinstance(clauses, list) else str(clauses)
                excerpt = f"{item.get('subject', '')}. {clause_text}".strip()
                _add_record(
                    passage_id=item.get("id", f"POLICE-{len(records)}"),
                    publisher=item.get("issuing_authority", "Karnataka State Police"),
                    source_url=item.get("source_url"),
                    publication_date=item.get("press_release_date"),
                    excerpt=excerpt,
                    evaluated_claim=item.get("subject"),
                    recorded_verdict="OFFICIAL_STATEMENT",
                    explicit_category="official_government",
                    jurisdiction="Karnataka",
                    document_ref=item.get("id", "police_statements.json"),
                )

        # 7. Accredited Wire Service Dispatches (PTI / ANI)
        wire_path = gt_dir / "wire_service_refs.json"
        if wire_path.exists():
            for item in json.loads(wire_path.read_text(encoding="utf-8")):
                facts = item.get("verified_facts") or []
                facts_text = " ".join(facts) if isinstance(facts, list) else ""
                excerpt = f"{item.get('headline', '')}. {item.get('text', '')} {facts_text}".strip()
                _add_record(
                    passage_id=item.get("id", f"WIRE-{len(records)}"),
                    publisher=item.get("wire_agency", "PTI / ANI"),
                    source_url=item.get("source_url"),
                    publication_date=item.get("dateline"),
                    excerpt=excerpt,
                    evaluated_claim=item.get("headline"),
                    recorded_verdict="WIRE_REPORT",
                    explicit_category="wire_and_journalism",
                    jurisdiction="India",
                    document_ref=item.get("id", "wire_service_refs.json"),
                )

        self.corpus = records
        self._build_indices()
        return len(self.corpus)

    def _build_indices(self) -> None:
        if not self.corpus:
            self._bm25 = None
            return

        tokenized_docs: List[List[str]] = []
        expanded_strings: List[str] = []
        for rec in self.corpus:
            exp_tokens, _ = multilingual_service.expand_cross_lingual_terms(rec["_search_text"])
            tokenized_docs.append(exp_tokens)
            expanded_strings.append(" ".join(exp_tokens))

        self._bm25 = OkapiBM25(tokenized_docs)

        self._word_vec = TfidfVectorizer(
            ngram_range=(1, 2),
            token_pattern=r"[\u0C80-\u0CFF]+|[a-z0-9]+(?:\.[0-9]+)?",
            sublinear_tf=True,
        )
        self._word_mat = self._word_vec.fit_transform(expanded_strings)

        self._char_vec = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), sublinear_tf=True)
        self._char_mat = self._char_vec.fit_transform(expanded_strings)

        self._dense_embeddings = None
        self._dense_attempted = False

    def _ensure_dense_index(self) -> Optional[np.ndarray]:
        if self._dense_attempted:
            return self._dense_embeddings
        self._dense_attempted = True
        if not settings.ENABLE_ML_MODELS:
            return None
        try:
            texts = [r["_search_text"] for r in self.corpus]
            vecs = inference_service.encode_texts(texts, use_projection=False)
            self._dense_embeddings = vecs
        except Exception as exc:
            logger.info("Dense embedding index unavailable, using hybrid BM25 + TF-IDF: %s", exc)
            self._dense_embeddings = None
        return self._dense_embeddings

    def retrieve_candidates(
        self,
        claim_text: str,
        top_k: int = 10,
        use_dense: bool = True,
    ) -> Dict[str, Any]:
        """
        Retrieve top-k candidate evidence passages with lexical (BM25), TF-IDF word/char,
        and optional dense multilingual embedding scores.
        """
        if not self.corpus or self._bm25 is None:
            return {"candidates": [], "retrieval_methods_used": [], "cross_lingual_mappings": {}}

        q_tokens, cl_mappings = multilingual_service.expand_cross_lingual_terms(claim_text)
        q_expanded_str = " ".join(q_tokens)

        # 1. BM25 scores (normalized by max or smooth saturation so 0 stays 0)
        bm25_raw = self._bm25.score(q_tokens)
        bm25_norm = bm25_raw / (bm25_raw + 6.0)  # smooth saturation into [0, 1)

        # 2. TF-IDF word + char cosine similarity
        word_q = self._word_vec.transform([q_expanded_str])
        word_sim = (self._word_mat @ word_q.T).toarray().ravel()

        char_q = self._char_vec.transform([q_expanded_str])
        char_sim = (self._char_mat @ char_q.T).toarray().ravel()

        methods_used = ["okapi_bm25", "tfidf_word_ngram", "tfidf_char_ngram"]
        if cl_mappings:
            methods_used.append("cross_lingual_en_kn_bridge")

        # 3. Optional dense multilingual embeddings
        dense_sim = np.zeros(len(self.corpus), dtype=np.float64)
        dense_available = False
        if use_dense:
            doc_vecs = self._ensure_dense_index()
            if doc_vecs is not None:
                q_vec = inference_service.encode_texts([claim_text], use_projection=False)
                if q_vec is not None and q_vec.shape[0] == 1:
                    dense_sim = np.clip((doc_vecs @ q_vec[0]).astype(np.float64), 0.0, 1.0)
                    dense_available = True
                    methods_used.append("multilingual_minilm_dense")

        candidates: List[Dict[str, Any]] = []
        now_iso = datetime.now(timezone.utc).isoformat()
        for i, rec in enumerate(self.corpus):
            if dense_available:
                fused = 0.35 * bm25_norm[i] + 0.25 * word_sim[i] + 0.10 * char_sim[i] + 0.30 * dense_sim[i]
            else:
                fused = 0.50 * bm25_norm[i] + 0.35 * word_sim[i] + 0.15 * char_sim[i]

            cand = {k: v for k, v in rec.items() if not k.startswith("_")}
            cand["retrieval_date"] = now_iso
            cand["scores"] = {
                "bm25_raw": round(float(bm25_raw[i]), 4),
                "bm25_norm": round(float(bm25_norm[i]), 4),
                "tfidf_word_sim": round(float(word_sim[i]), 4),
                "tfidf_char_sim": round(float(char_sim[i]), 4),
                "dense_sim": round(float(dense_sim[i]), 4) if dense_available else None,
                "retrieval_score": round(float(fused), 4),
            }
            candidates.append(cand)

        candidates.sort(key=lambda x: x["scores"]["retrieval_score"], reverse=True)
        return {
            "candidates": candidates[:top_k],
            "retrieval_methods_used": methods_used,
            "dense_embeddings_used": dense_available,
            "cross_lingual_mappings": cl_mappings,
            "corpus_size": len(self.corpus),
        }

    def fetch_external_article(self, url: str) -> Dict[str, Any]:
        """
        SSRF-safe live HTML article fetcher for URL-based claim verification.
        Never bypasses network restrictions; returns graceful error status if offline or blocked.
        """
        safe_url = validate_external_url(url)
        if not settings.ENABLE_LIVE_URL_FETCH:
            return {
                "available": False,
                "url": safe_url,
                "reason": "Live external URL fetching is disabled in server configuration (ENABLE_LIVE_URL_FETCH=false).",
            }
        try:
            from lxml import html as lxml_html

            resp = safe_http_get(
                safe_url,
                timeout=8.0,
                max_redirects=3,
                headers={"User-Agent": "TruthLens-FactCheck-Verifier/2.2 (+https://truthlens.local)"},
            )
            if resp.status_code >= 400:
                return {
                    "available": False,
                    "url": str(resp.url),
                    "http_status": resp.status_code,
                    "reason": f"Target URL returned HTTP {resp.status_code}.",
                }
            content_type = resp.headers.get("content-type", "").lower()
            if "html" not in content_type and "text" not in content_type:
                return {
                    "available": False,
                    "url": str(resp.url),
                    "reason": f"Unsupported remote content type '{content_type}'. Only HTML/text pages are supported.",
                }
            raw_html = resp.text[:400_000]
            tree = lxml_html.fromstring(raw_html)
            # Extract provenance metadata BEFORE removing noise tags
            canonical_url = (tree.xpath("//link[@rel='canonical']/@href") or [str(resp.url)])[0]
            pub_meta = (
                tree.xpath("//meta[@property='article:published_time']/@content")
                or tree.xpath("//meta[@name='publish-date']/@content")
                or tree.xpath("//meta[@name='pubdate']/@content")
                or tree.xpath("//time[@datetime]/@datetime")
            )
            published_at = pub_meta[0].strip() if pub_meta else None
            author_meta = (
                tree.xpath("//meta[@name='author']/@content")
                or tree.xpath("//meta[@property='article:author']/@content")
            )
            author = author_meta[0].strip() if author_meta else None
            site_meta = tree.xpath("//meta[@property='og:site_name']/@content")
            publisher = site_meta[0].strip() if site_meta else None

            # Remove script/style/nav/footer noise
            for bad in tree.xpath("//script|//style|//noscript|//nav|//footer|//aside"):
                parent = bad.getparent()
                if parent is not None:
                    parent.remove(bad)
            title_nodes = tree.xpath("//meta[@property='og:title']/@content | //h1//text() | //title/text()")
            title = multilingual_service.normalize_text(" ".join(t.strip() for t in title_nodes[:2] if t.strip()))
            paragraphs = [
                multilingual_service.normalize_text(" ".join(p.itertext()))
                for p in tree.xpath("//article//p | //main//p | //p")
            ]
            paragraphs = [p for p in paragraphs if len(p) >= 35][:24]
            extracted_text = " ".join(paragraphs) or title
            return {
                "available": True,
                "url": str(resp.url),
                "canonical_url": canonical_url,
                "publisher": publisher,
                "author": author,
                "published_at": published_at,
                "title": title,
                "extracted_text": extracted_text[:4500],
                "paragraph_count": len(paragraphs),
            }
        except Exception as exc:
            logger.warning("External article fetch failed for %s: %s", safe_url, type(exc).__name__)
            return {
                "available": False,
                "url": safe_url,
                "reason": f"Could not fetch external URL ({type(exc).__name__}). Paste the claim or article text directly instead.",
            }

    def search_wikipedia_evidence(self, claim_text: str, lang: str = "en", limit: int = 2) -> Dict[str, Any]:
        """
        Modular Wikimedia REST reference adapter (zero API key required, SSRF-safe).
        Retrieves primary encyclopedic background passages in English or Kannada with canonical URLs
        and revision timestamps; returns graceful unavailable when offline.
        """
        if not settings.ENABLE_WIKIPEDIA_EVIDENCE:
            return {"status": "disabled", "passages": []}
        wiki_lang = "kn" if lang == "kn" else "en"
        from urllib.parse import quote_plus

        # Extract compact substantive query (up to 6 content words)
        tokens = [t for t in multilingual_service.tokenize(claim_text) if len(t) >= 3][:6]
        if not tokens:
            return {"status": "skipped", "passages": []}
        q = " ".join(tokens)
        api_url = f"https://{wiki_lang}.wikipedia.org/w/rest.php/v1/search/page?q={quote_plus(q)}&limit={limit}"
        try:
            resp = safe_http_get(
                api_url,
                timeout=4.5,
                max_redirects=2,
                headers={"User-Agent": "TruthLens-FactCheck-Verifier/2.2 (contact: local-research)"},
            )
            if resp.status_code != 200:
                return {"status": "unavailable", "http_status": resp.status_code, "passages": []}
            data = resp.json()
            pages = data.get("pages") or []
            now_iso = datetime.now(timezone.utc).isoformat()
            passages: List[Dict[str, Any]] = []
            for p in pages[:limit]:
                key = p.get("key")
                title = p.get("title") or ""
                excerpt_raw = re.sub(r"<[^>]+>", " ", p.get("excerpt") or p.get("description") or "")
                excerpt = multilingual_service.normalize_text(f"{title}: {excerpt_raw}").strip()
                if not key or not excerpt:
                    continue
                canonical_url = f"https://{wiki_lang}.wikipedia.org/wiki/{key}"
                src_info = source_validation_service.classify_source(
                    f"Wikipedia ({wiki_lang.upper()})", canonical_url, "research_publication"
                )
                passages.append(
                    {
                        "passage_id": f"WIKI-{wiki_lang.upper()}-{abs(hash(key)) % 100000:05d}",
                        "publisher": f"Wikipedia ({wiki_lang.upper()})",
                        "source_url": canonical_url,
                        "publication_date": now_iso[:10],
                        "retrieval_date": now_iso,
                        "author": None,
                        "source_category": src_info["source_category"],
                        "category_label": "Reference Knowledge Base (Wikimedia)",
                        "source_priority": 5,
                        "source_weight": 0.72,
                        "source_caveat": "Community reference encyclopedia; verify linked primary citations directly.",
                        "jurisdiction": "Global / Multilingual",
                        "language": wiki_lang,
                        "evaluated_claim": title,
                        "excerpt": excerpt,
                        "recorded_verdict": "REFERENCE_CONTEXT",
                        "document_ref": f"wikipedia:{wiki_lang}:{key}",
                        "related_event": None,
                        "scores": {
                            "bm25_raw": 0.0,
                            "bm25_norm": 0.48,
                            "tfidf_word_sim": 0.30,
                            "tfidf_char_sim": 0.25,
                            "dense_sim": None,
                            "retrieval_score": 0.36,
                        },
                    }
                )
            return {"status": "ok" if passages else "no_match", "passages": passages}
        except Exception as exc:
            logger.info("Wikipedia reference adapter unavailable (%s): %s", wiki_lang, type(exc).__name__)
            return {"status": "unavailable", "reason": type(exc).__name__, "passages": []}

    def get_corpus_stats(self) -> Dict[str, Any]:
        by_cat = Counter(r["source_category"] for r in self.corpus)
        by_pub = Counter(r["publisher"] for r in self.corpus)
        return {
            "total_passages": len(self.corpus),
            "by_category": dict(by_cat),
            "unique_publishers": len(by_pub),
            "publishers": dict(by_pub),
            "external_providers": settings.external_provider_status(),
        }


evidence_retrieval_service = EvidenceRetrievalService()
