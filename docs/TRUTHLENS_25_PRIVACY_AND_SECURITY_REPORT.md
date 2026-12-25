# TruthLens 2.5 — Privacy, Security & Community Signal Threat Model (Part 10)

**Date:** 2026-12-25

---

## 1. Threat Model & Implemented Controls

| Threat Vector | Implemented Mitigation in TruthLens 2.5 | Verification |
|---|---|---|
| **Malicious Uploads / Executables / Polyglots** | Strict extension allowlist (`.jpg`, `.jpeg`, `.png`, `.webp`, `.pdf`, `.mp4`, `.webm`), explicit denylist (`.exe`, `.bat`, `.ps1`, `.sh`, `.html`, `.svg`, `.js`, `.php`), magic-byte signature validation, 15 MB cap, and PIL full decode check. | Verified (`test_community_signal_security_exif_stripping_and_delayed_matching_journey` rejects `.exe` & spoofed `.jpg` with `400`). |
| **Path Traversal & Storage Path Leakage** | Rejects `..`, `/`, `\` in filenames; enforces resolved parent directory check (`_restricted_dir.resolve() in orig_path.parents`); never exposes file paths in API responses. | Verified in `community_signal_service._validate_and_store_attachment`. |
| **EXIF / GPS Metadata Leakage** | Uploaded photos are re-encoded pixel-only via Pillow into `redacted_previews/` (`exif_stripped = 1`); restricted originals stay segregated outside public routes. | Verified: PIL `getexif()` returns **0 tags** on saved redacted JPEG after uploading EXIF-tagged photo! |
| **Precise Location & Contact Disclosure** | Stored strictly in segregated `community_report_private_meta` (consent-gated for exact location); excluded from public receipt status, redacted public summaries, and public SSE streams. | Verified (`private_witness@example.org` and `Pillar 14` absent from public status & public list). |
| **Unauthorized Reviewer Access & Enumeration** | Unpredictable 48-bit random `CS-<12 hex>` IDs + 144-bit hashed `receipt_token`; all `/api/v1/community/reviewer/*` and `/api/v1/sources` mutation endpoints require valid Bearer JWT (`401` otherwise); reviewer SSE events filtered out of public SSE/polling streams. | Verified (`401` on reviewer console & source mutations; `scope == 'public'` enforced on anonymous SSE polling). |
| **Defamation, Doxxing & Fake Reports** | Automated screening flags phone numbers, emails, threats, and named-person criminal allegations; raw reports are NEVER public by default and NEVER enter news verification as supporting evidence. | Verified (`community_reports_used_as_news_evidence = False`). |
| **SSRF on Admin Feed Registration** | `POST /api/v1/sources` runs `validate_external_url()`, rejecting localhost, private RFC1918 ranges, cloud metadata IPs, and non-HTTP(S) schemes. | Verified (`400` for `http://127.0.0.1:8000/rss`). |
| **Retention & Self-Deletion** | Configurable 90-day retention expiration (`expire_old_reports()`) + anonymous self-deletion via `DELETE /api/v1/community/reports/{id}` with `X-Receipt-Token` (deletes DB rows + disk files). | Verified (`403` wrong token, `200` valid token, `404` afterward). |

---

## 2. Honest Anonymity Limitations

TruthLens explicitly informs every submitter that **absolute anonymity cannot be guaranteed**: web server access logs, ISP/network metadata, or identifying details embedded inside uploaded photos/videos/prose could reveal identity. Multi-worker distributed rate limiting (Redis) and antivirus scanning (ClamAV) remain optional external staging integrations.
