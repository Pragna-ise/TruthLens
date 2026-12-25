# TruthLens 2.6 — Live News Reliability & Publisher Source Diversity Report

**Mandatory Requirement C Status:** **IMPLEMENTED, LIVE-AUDITED & EXPOSED IN API + DASHBOARD**  
**Primary Modules:** `backend/app/services/source_diversity_service.py`, `backend/app/services/live_news_service.py`, `backend/app/api/v1/endpoints/sources.py`, `frontend/src/pages/SourceManagementPage.jsx`  
**Live Audit Snapshot:** `outputs/v26_source_diversity_eval.json` + Live Browser UAT snapshot (`208` stored articles)

---

## 1. Live News Processing & Real-Time SSE Reliability

- **Automatic Background Polling:** `live_ingestion_scheduler.py` polls due active RSS feeds continuously (verified live during UAT: stored articles rose automatically from `193 -> 199 -> 208` without manual browser refresh).
- **Strict Processing State Clarity:** `LiveNewsPage.jsx` displays `PROCESSING / PENDING` or `PROCESSING FAILED` badges whenever `processing_status !== 'completed'` — never showing a premature verified verdict while background verification is still executing.
- **SSRF Redirect Hardening:** `live_news_service.py` `poll_single_source()` now disables blind HTTP redirects (`follow_redirects=False`) and validates every `301/302/303/307/308` redirect hop through `validate_external_url(..., resolve_dns=True)`.
- **Restart Recovery:** On backend startup, `recover_unfinished_articles()` resumes any `pending`, interrupted `processing`, or retryable `failed` (`attempts < 3`) articles from SQLite. Verified live during v2.6 backend server restart (`199 / 199` completed, `0` failed).

---

## 2. Mandatory Requirement C — Real Publisher & Source Diversity Metrics

TruthLens 2.6 **never equates 11 configured RSS feeds with 11 independent publishers**. Real database telemetry exposed via `GET /api/v1/sources/diversity` and the **Source Management -> Publisher & Source Diversity Evaluation Dashboard** reveals substantial concentration and language skew:

### Live Fleet & Concentration Metrics (Snapshot: `195` CLI audit / `208` UAT live snapshot)
| Diversity Metric | CLI Snapshot (`195` articles) | Live UAT Snapshot (`208` articles) |
|---|---:|---:|
| Configured RSS Feeds | `11` | `11` |
| Healthy Feeds | `9` (`81.8%` fleet uptime) | `9` (`81.8%` fleet uptime) |
| Unavailable Feeds | `2` (PIB `HTTP 403`, Vijaya Karnataka `HTTP 404`) | `2` (PIB `HTTP 403`, Vijaya Karnataka `HTTP 404`) |
| Unique Parent Organizations Configured | **`9`** (The Hindu Group operates 3 feeds) | **`9`** |
| Unique Healthy Parent Organizations | **`7`** | **`7`** |
| **True Healthy Original Publishers (Excl. Aggregators)** | **`6`** (`Google News Kannada` excluded) | **`6`** |
| Publisher Concentration (**HHI**) | **`2474.8`** (Moderately Concentrated) | **`2486.4`** (Moderately Concentrated) |
| Top Parent Org Share (`The Hindu Group`) | **`41.03%`** | **`40.87%`** (`85` articles) |
| Top-2 Parent Orgs Share (`The Hindu` + `Indian Express`) | **`61.03%`** | **`61.06%`** (`127` articles) |
| Syndicated Content % (Wire + Shingles) | `2.05%` (`IANS: 3`, `PTI: 1`) | `1.92%` |
| Duplicate / Near-Duplicate Content % | `0.51%` | `0.48%` |
| Language Split (`EN / KN / Mixed`) | `88.21% / 8.72% / 3.08%` | `88.46% / 8.65% / 2.88%` |

### Parent Organization Breakdown (Live UAT `208` Articles)
1. **The Hindu Group** (3 feeds: National, Business, Technology) — `85` articles (`40.87%`)
2. **The Indian Express Group** — `42` articles (`20.19%`)
3. **Google News (Aggregator — NOT an original publisher)** — `31` articles (`14.90%`)
4. **OneIndia (Greynium)** — `24` articles (`11.54%`)
5. **Alt News** (Independent Fact-Checker) — `10` articles (`4.81%`)
6. **Factly** (Independent Fact-Checker) — `9` articles (`4.33%`)
7. **BBC News** — `7` articles (`3.37%`)
8. **Press Information Bureau (PIB)** — `0` articles (`BLOCKED HTTP 403`)
9. **Vijaya Karnataka (Times Group)** — `0` articles (`NOT_FOUND HTTP 404`)

---

## 3. Explicit Source Diversity Limitations Surfaced to Users

The API and Source Management UI explicitly warn users about all 6 real diversity weaknesses:
1. `The Hindu Group` operates 3 separate feeds representing **one** parent publisher, not 3 independent organizations.
2. `Google News Kannada` is an aggregator and is excluded from original publisher counts.
3. High concentration (`HHI ~2486`, top publisher `~41%`, top 2 `~61%`) limits independent cross-publisher corroboration.
4. Severe language imbalance (`~88.5%` EN vs `~11.5%` KN/Mixed) degrades Kannada DB-only verification coverage.
5. `PIB India` (`HTTP 403`) is blocked upstream, leaving `0` live official government RSS releases in the current feed set.
6. `Vijaya Karnataka` (`HTTP 404`) is unavailable upstream, leaving only `OneIndia Kannada` as a healthy original Kannada publisher feed.
