# TruthLens 2.4 — Security & Privacy Audit Report (Part B6)

**Date:** 2026-12-25  
**Artifact:** `outputs/v24_npm_audit_after_fix.json`

---

## 1. Frontend Dependency Vulnerability Remediation (`npm audit`)

- **TruthLens 2.3 Baseline:** 5 advisories detected in `frontend/package-lock.json`:
  - `vite <=6.4.5` (**Critical** — server fs/arbitrary file & `launch-editor` advisories)
  - `react-router` / `react-router-dom` (**High** — SSR/XSS/ReDoS/CSRF advisories)
  - `source-map-js 1.0.0–1.2.1` (**High** — event-loop DoS)
  - `semver 6.0.0–6.3.1` (**Moderate** — ReDoS)
- **TruthLens 2.4 Action:** Executed non-breaking `npm audit fix` (no `--force` breaking upgrades). Vite upgraded cleanly to **`6.4.6`** along with patched `react-router`, `source-map-js`, and `semver` resolutions.
- **Post-Fix Verification:**
  - `npm audit`: **`found 0 vulnerabilities`** (177 packages audited).
  - `npm test` (Vitest): **8 / 8 tests passed**.
  - `npm run build` (Vite 6.4.6): **Succeeded in 9.18s** with route-level code splitting.

---

## 2. Application Security & Access Control Audit (v2.4 Endpoints)

| Security Control | Implementation in TruthLens 2.4 | Test Verification |
|---|---|---|
| **Cross-User Private Resource Isolation** | `narrative_investigations` (Narrative & Information DNA) and `GET /api/v1/investigations/{id}/stability` enforce strict owner checks (`user_id == requester_id`, returning HTTP `403` to other users and hiding private items from anonymous/other-user list queries). | Verified in `test_part_d_verdict_stability_explorer_and_ownership`, `test_narrative_f12_to_f20`, and `test_dna_s14_to_s20` (all `403`). |
| **SSRF & Unsafe Redirect Protection** | All external article URLs submitted to `/api/v1/narratives` and `/api/v1/dna` pass through `evidence_retrieval_service.fetch_external_article()` -> `validate_external_url(resolve_dns=True)` rejecting private IPs, localhost, metadata endpoints (`169.254.169.254`), non-HTTP(S) schemes, and embedded credentials. | Verified by 7 SSRF test vectors in `test_truthlens_v2.py`. |
| **Bounded Resource Ingestion** | Narrative & DNA endpoints enforce Pydantic schema validation (`max_length` on URLs/articles/text) and `MAX_ARTICLES_PER_INVESTIGATION = 25`. | Verified in `narratives.py` & `dna.py`. |
| **Secret Hygiene** | Zero secrets committed; `backend/.env` remains excluded from Git; `.env.example` updated with placeholders only. | Verified via `git status` and `.gitignore`. |
| **Backup & Restore Integrity** | Online SQLite backup (`scripts/backup_database.py`) now resolves the exact canonical runtime DB via `settings.resolve_sqlite_path()` and enforces `PRAGMA integrity_check = ok`. | Verified (`backups/truthlens_sqlite_20261225T090312Z.db` + automated benchmark check). |
| **Remaining Staging Gaps** | Rate limiting remains in-process memory (single-worker); PostgreSQL TLS/roles and Redis-backed distributed rate limiting require an external staging environment. | Marked **`BLOCKED`** for multi-worker production staging. |
