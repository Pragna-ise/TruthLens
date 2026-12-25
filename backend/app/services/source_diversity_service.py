"""
TruthLens 2.6 Publisher & Source Diversity Evaluation Service (Mandatory Requirement C)
---------------------------------------------------------------------------------------
Computes transparent, strictly database-grounded diversity & concentration metrics from
`news_sources`, `source_health_history`, and `live_news_items`:
  - Healthy vs configured feeds
  - Unique parent publishing organizations (NEVER equates 11 RSS feeds with 11 independent orgs!)
  - Explicit aggregator separation (e.g., Google News Kannada != original publisher)
  - Publisher concentration (top-org share %, top-2 share %, Herfindahl-Hirschman Index)
  - Syndicated content percentage (wire agency attribution + high-shingle overlap)
  - Duplicate & near-duplicate content percentage
  - Independent reporting-path count
  - English / Kannada / Code-mixed distribution (feeds AND stored articles)
  - Historical feed availability over time from `source_health_history`
  - Explicit, honest diversity limitations
"""

from __future__ import annotations

from collections import Counter, defaultdict
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Set, Tuple

from ..db.database import TruthLensDatabase, db
from .article_provenance_utils import canonical_url, detect_agency, jaccard, shingles


def classify_parent_organization(publisher_name: str, source_url: Optional[str] = None) -> Dict[str, Any]:
    """Map individual RSS feed names onto their true parent publishing organization & role."""
    low = (publisher_name or "Unknown").strip().lower()
    url_low = (source_url or "").lower()

    if low.startswith("the hindu") or "thehindu.com" in url_low:
        return {"parent_org": "The Hindu Group", "is_aggregator": False, "org_type": "national_news_publisher"}
    if "indian express" in low or "indianexpress.com" in url_low:
        return {"parent_org": "The Indian Express Group", "is_aggregator": False, "org_type": "national_news_publisher"}
    if "bbc" in low or "bbci.co.uk" in url_low:
        return {"parent_org": "BBC News", "is_aggregator": False, "org_type": "international_broadcaster"}
    if "alt news" in low or "altnews" in low:
        return {"parent_org": "Alt News", "is_aggregator": False, "org_type": "independent_fact_checker"}
    if "factly" in low:
        return {"parent_org": "Factly", "is_aggregator": False, "org_type": "independent_fact_checker"}
    if "oneindia" in low:
        return {"parent_org": "OneIndia (Greynium)", "is_aggregator": False, "org_type": "regional_digital_publisher"}
    if "vijaya karnataka" in low or "vijaykarnataka" in url_low or "times of india" in low or "indiatimes.com" in url_low:
        return {"parent_org": "Times Group (BCCL)", "is_aggregator": False, "org_type": "national_regional_media_group"}
    if "deccan herald" in low or "deccanherald.com" in url_low or "prajavani" in low:
        return {"parent_org": "The Printers (Mysore) — Deccan Herald", "is_aggregator": False, "org_type": "regional_national_publisher"}
    if "mint" == low or "livemint" in url_low or "hindustan times" in low or "hindustantimes.com" in url_low:
        return {"parent_org": "HT Media Group", "is_aggregator": False, "org_type": "national_news_publisher"}
    if "ndtv" in low or "ndtvnews" in url_low:
        return {"parent_org": "NDTV (AMG Media Networks)", "is_aggregator": False, "org_type": "national_broadcaster"}
    if "vishvas" in low or "vishvasnews.com" in url_low:
        return {"parent_org": "Vishvas News (IFCN Fact-Checker)", "is_aggregator": False, "org_type": "independent_fact_checker"}
    if "tv9" in low or "tv9kannada.com" in url_low:
        return {"parent_org": "TV9 Network (ABCL)", "is_aggregator": False, "org_type": "regional_broadcaster"}
    if "public tv" in low or "publictv.in" in url_low:
        return {"parent_org": "Writemen Media (Public TV Kannada)", "is_aggregator": False, "org_type": "regional_broadcaster"}
    if "vijayavani" in low or "vijayavani.net" in url_low:
        return {"parent_org": "VRL Media (Vijayavani)", "is_aggregator": False, "org_type": "regional_print_digital"}
    if "google news" in low or "news.google.com" in url_low:
        return {"parent_org": "Google News (Aggregator)", "is_aggregator": True, "org_type": "news_aggregator"}
    if "pib" in low or "press information bureau" in low or "pib.gov.in" in url_low:
        return {"parent_org": "Press Information Bureau (Govt of India)", "is_aggregator": False, "org_type": "official_government"}
    return {"parent_org": publisher_name.strip() or "Unknown", "is_aggregator": False, "org_type": "other_publisher"}


class SourceDiversityService:
    """Computes genuine publisher diversity, syndication, concentration & uptime telemetry."""

    def __init__(self, database: Optional[TruthLensDatabase] = None):
        self.db = database or db

    def evaluate_diversity(self, max_articles: int = 500) -> Dict[str, Any]:
        with self.db.connection() as conn:
            src_rows = [dict(r) for r in conn.execute("SELECT * FROM news_sources ORDER BY name ASC").fetchall()]
            art_rows = [
                dict(r)
                for r in conn.execute(
                    "SELECT id, provider_id, publisher, title, summary, source_url, language, category, source_category, published_at, retrieved_at FROM live_news_items ORDER BY retrieved_at DESC LIMIT ?",
                    (max_articles,),
                ).fetchall()
            ]
            hist_rows = [
                dict(r)
                for r in conn.execute(
                    "SELECT source_id, health_state, http_status, attempted_at, latency_ms FROM source_health_history ORDER BY attempted_at DESC LIMIT 1000"
                ).fetchall()
            ]

        # 1. Feed vs Parent Organization Audit
        configured_feeds = len(src_rows)
        active_feeds = sum(1 for s in src_rows if bool(s["is_active"]))
        healthy_feeds = sum(1 for s in src_rows if bool(s["is_active"]) and s["health_state"] == "HEALTHY")
        unavailable_feeds = [
            {
                "id": s["id"],
                "name": s["name"],
                "language": s["language"],
                "health_state": s["health_state"] if bool(s["is_active"]) else "DISABLED",
                "last_http_status": s.get("last_http_status"),
                "last_error": s.get("last_error"),
            }
            for s in src_rows
            if (not bool(s["is_active"])) or s["health_state"] != "HEALTHY"
        ]

        feed_parent_map: Dict[str, List[str]] = defaultdict(list)
        healthy_parent_orgs: Set[str] = set()
        healthy_original_orgs: Set[str] = set()
        aggregator_feeds: List[str] = []
        feeds_by_lang: Counter = Counter()

        for s in src_rows:
            meta = classify_parent_organization(s["name"], s.get("url"))
            p_org = meta["parent_org"]
            feed_parent_map[p_org].append(s["name"])
            feeds_by_lang[s["language"]] += 1
            if meta["is_aggregator"]:
                aggregator_feeds.append(s["name"])
            if bool(s["is_active"]) and s["health_state"] == "HEALTHY":
                healthy_parent_orgs.add(p_org)
                if not meta["is_aggregator"]:
                    healthy_original_orgs.add(p_org)

        multi_feed_orgs = {org: feeds for org, feeds in feed_parent_map.items() if len(feeds) > 1}

        # 2. Article-Level Publisher Concentration, Language Split, Syndication & Duplicates
        total_articles = len(art_rows)
        org_article_counts: Counter = Counter()
        lang_article_counts: Counter = Counter()
        cat_article_counts: Counter = Counter()
        org_types: Dict[str, str] = {}
        org_is_agg: Dict[str, bool] = {}

        seen_canon_urls: Set[str] = set()
        seen_title_sigs: Set[str] = set()
        duplicate_count = 0
        wire_agency_count = 0
        wire_agencies_seen: Counter = Counter()
        article_shingles: List[Tuple[str, str, Set[str]]] = []  # (id, parent_org, 4-gram shingles)
        syndicated_ids: Set[str] = set()
        non_syndicated_original_orgs: Set[str] = set()

        for a in art_rows:
            meta = classify_parent_organization(a["publisher"], a.get("source_url"))
            p_org = meta["parent_org"]
            org_article_counts[p_org] += 1
            org_types[p_org] = meta["org_type"]
            org_is_agg[p_org] = meta["is_aggregator"]
            lang_article_counts[a.get("language") or "unknown"] += 1
            cat_article_counts[a.get("source_category") or "wire_and_journalism"] += 1

            c_url = canonical_url(a.get("source_url"))
            t_sig = "".join(ch for ch in (a.get("title") or "").lower() if ch.isalnum() or ("\u0C80" <= ch <= "\u0CFF"))[:65]
            is_dup = False
            if c_url and c_url in seen_canon_urls:
                is_dup = True
            elif t_sig and len(t_sig) >= 18 and t_sig in seen_title_sigs:
                is_dup = True
            if c_url:
                seen_canon_urls.add(c_url)
            if t_sig:
                seen_title_sigs.add(t_sig)
            if is_dup:
                duplicate_count += 1

            full_text = f"{a.get('title') or ''}. {a.get('summary') or ''}"
            ag = detect_agency(full_text, a.get("publisher") or "")
            if ag:
                wire_agency_count += 1
                wire_agencies_seen[ag] += 1
                syndicated_ids.add(a["id"])
            article_shingles.append((a["id"], p_org, shingles(full_text, 4)))

        # Cross-organization near-verbatim shingle syndication check (bounded for speed on up to 250 latest items)
        sample_for_shingles = article_shingles[:250]
        for i in range(len(sample_for_shingles)):
            id_i, org_i, sh_i = sample_for_shingles[i]
            if len(sh_i) < 5:
                continue
            for j in range(i + 1, len(sample_for_shingles)):
                id_j, org_j, sh_j = sample_for_shingles[j]
                if org_i == org_j or len(sh_j) < 5:
                    continue
                if jaccard(sh_i, sh_j) >= 0.35:
                    syndicated_ids.add(id_j)

        for a in art_rows:
            meta = classify_parent_organization(a["publisher"], a.get("source_url"))
            if (not meta["is_aggregator"]) and (a["id"] not in syndicated_ids):
                non_syndicated_original_orgs.add(meta["parent_org"])

        # Publisher concentration (HHI & shares)
        publisher_breakdown: List[Dict[str, Any]] = []
        hhi = 0.0
        for p_org, cnt in org_article_counts.most_common():
            share_pct = round((cnt / max(1, total_articles)) * 100.0, 2)
            hhi += share_pct * share_pct
            publisher_breakdown.append(
                {
                    "parent_organization": p_org,
                    "org_type": org_types.get(p_org, "other"),
                    "is_aggregator": org_is_agg.get(p_org, False),
                    "configured_feeds": feed_parent_map.get(p_org, []),
                    "article_count": cnt,
                    "share_pct": share_pct,
                }
            )
        hhi = round(hhi, 1)
        concentration_band = (
            "highly_concentrated" if hhi >= 2500 else ("moderately_concentrated" if hhi >= 1500 else "unconcentrated")
        )
        top_org = publisher_breakdown[0] if publisher_breakdown else None
        top_2_share = round(sum(x["share_pct"] for x in publisher_breakdown[:2]), 2)

        # 3. Historical Feed Availability Over Time
        hist_by_src: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
        for h in hist_rows:
            hist_by_src[h["source_id"]].append(h)

        availability_by_source: List[Dict[str, Any]] = []
        total_polls = 0
        total_healthy_polls = 0
        for s in src_rows:
            sid = s["id"]
            h_list = hist_by_src.get(sid, [])
            polls = len(h_list)
            ok_polls = sum(1 for h in h_list if h["health_state"] == "HEALTHY")
            total_polls += polls
            total_healthy_polls += ok_polls
            latencies = [h["latency_ms"] for h in h_list if h.get("latency_ms") is not None]
            availability_by_source.append(
                {
                    "source_id": sid,
                    "name": s["name"],
                    "parent_organization": classify_parent_organization(s["name"], s.get("url"))["parent_org"],
                    "language": s["language"],
                    "current_health_state": s["health_state"] if bool(s["is_active"]) else "DISABLED",
                    "polls_recorded": polls,
                    "healthy_polls": ok_polls,
                    "uptime_pct": round((ok_polls / polls) * 100.0, 1) if polls > 0 else None,
                    "avg_latency_ms": round(sum(latencies) / len(latencies), 1) if latencies else None,
                    "last_http_status": s.get("last_http_status"),
                    "last_error": s.get("last_error"),
                }
            )

        # 4. Language Distribution & Explicit Diversity Limitations
        en_articles = lang_article_counts.get("en", 0)
        kn_articles = lang_article_counts.get("kn", 0)
        mixed_articles = lang_article_counts.get("mixed", 0)
        en_pct = round((en_articles / max(1, total_articles)) * 100.0, 2)
        kn_pct = round((kn_articles / max(1, total_articles)) * 100.0, 2)
        mixed_pct = round((mixed_articles / max(1, total_articles)) * 100.0, 2)

        syndicated_pct = round((len(syndicated_ids) / max(1, total_articles)) * 100.0, 2)
        duplicate_pct = round((duplicate_count / max(1, total_articles)) * 100.0, 2)

        limitations: List[str] = []
        if multi_feed_orgs:
            for org, flist in multi_feed_orgs.items():
                limitations.append(
                    f"Feed-vs-publisher overlap: {org} operates {len(flist)} separate feeds ({', '.join(flist)}), "
                    "which represent ONE parent publishing organization rather than independent publishers."
                )
        if aggregator_feeds:
            limitations.append(
                f"Aggregator feeds ({', '.join(aggregator_feeds)}) collect headlines from third-party outlets and "
                "must NOT be counted as an independent original publishing organization."
            )
        if top_org and top_org["share_pct"] >= 30.0:
            limitations.append(
                f"High publisher concentration: {top_org['parent_organization']} accounts for {top_org['share_pct']}% "
                f"of stored articles (HHI={hhi}, {concentration_band.replace('_', ' ')})."
            )
        if kn_pct + mixed_pct < 25.0:
            limitations.append(
                f"Severe language imbalance: Kannada ({kn_pct}%) + code-mixed ({mixed_pct}%) articles trail English ({en_pct}%), "
                "limiting Kannada database-only cross-corroboration."
            )
        for uf in unavailable_feeds:
            limitations.append(
                f"Unavailable feed: {uf['name']} ({uf['language'].upper()}) is currently {uf['health_state']} "
                f"({uf.get('last_error') or 'inactive'}), reducing primary/regional diversity."
            )

        return {
            "generated_at_utc": datetime.now(timezone.utc).isoformat(),
            "feed_summary": {
                "configured_feeds": configured_feeds,
                "active_feeds": active_feeds,
                "healthy_feeds": healthy_feeds,
                "unavailable_or_degraded_feeds_count": len(unavailable_feeds),
                "unavailable_or_degraded_feeds": unavailable_feeds,
                "unique_parent_organizations_configured": len(feed_parent_map),
                "unique_healthy_parent_organizations": len(healthy_parent_orgs),
                "unique_healthy_original_publishers_excluding_aggregators": len(healthy_original_orgs),
                "multi_feed_parent_organizations": multi_feed_orgs,
                "aggregator_feeds": aggregator_feeds,
                "configured_feeds_by_language": dict(feeds_by_lang),
            },
            "article_diversity_metrics": {
                "stored_articles_analyzed": total_articles,
                "independent_reporting_paths_count": len(non_syndicated_original_orgs),
                "independent_original_publishers_present": sorted(non_syndicated_original_orgs),
                "publisher_concentration": {
                    "herfindahl_hirschman_index": hhi,
                    "concentration_band": concentration_band,
                    "top_parent_organization": top_org["parent_organization"] if top_org else None,
                    "top_parent_org_share_pct": top_org["share_pct"] if top_org else 0.0,
                    "top_2_parent_orgs_share_pct": top_2_share,
                },
                "syndication_and_duplication": {
                    "syndicated_articles_count": len(syndicated_ids),
                    "syndicated_content_pct": syndicated_pct,
                    "explicit_wire_agency_articles": wire_agency_count,
                    "wire_agencies_detected": dict(wire_agencies_seen),
                    "duplicate_or_near_duplicate_count": duplicate_count,
                    "duplicate_content_pct": duplicate_pct,
                },
                "language_distribution": {
                    "en": {"count": en_articles, "pct": en_pct},
                    "kn": {"count": kn_articles, "pct": kn_pct},
                    "mixed": {"count": mixed_articles, "pct": mixed_pct},
                },
                "source_category_distribution": dict(cat_article_counts),
                "publisher_breakdown": publisher_breakdown,
            },
            "feed_availability_over_time": {
                "total_polls_recorded": total_polls,
                "total_healthy_polls": total_healthy_polls,
                "overall_fleet_uptime_pct": round((total_healthy_polls / total_polls) * 100.0, 1) if total_polls > 0 else None,
                "by_source": availability_by_source,
            },
            "diversity_limitations": limitations,
        }


source_diversity_service = SourceDiversityService()
