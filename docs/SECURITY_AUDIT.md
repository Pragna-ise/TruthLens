# TruthLens Security Audit (Baseline Archive)

**Audit Date:** 2026-12-23  
**Baseline Commit:** `1cc3a86`

> [!IMPORTANT]
> No secret or credential values from `backend/.env` are reproduced in this report.

---

## 1. Critical & High Findings

| ID | Severity | Location | Finding | Impact |
|---|---|---|---|---|
| SEC-01 | **CRITICAL** | `backend/.env` & `backend/.env.example` | Both files are byte-for-byte identical (SHA-256 `3abcf151b96c...`, 452 bytes). Any credential present in `.env` (including `NEO4J_PASSWORD`) was duplicated into `.env.example` and shipped in the ZIP archive. | Credential exposure in repository template and distributed archive. All credentials in the original archive must be treated as compromised and rotated. |
| SEC-02 | **HIGH** | `backend/app/main.py:25-31` | `CORSMiddleware` sets `allow_origins=["*"]` together with `allow_credentials=True`, `allow_methods=["*"]`, `allow_headers=["*"]`. | Invalid/insecure CORS policy; violates Fetch specification and permits cross-origin credentialed requests from arbitrary origins if reflected. |
| SEC-03 | **HIGH** | `backend/app/main.py:74-98`, `114-143` | `/api/youtube-meta?url=...` passes user-controlled `url` into `urllib.request.urlopen` without host allowlist or scheme/IP validation; returns raw `str(e)` on error. | SSRF / open proxy behavior and internal error leakage. |
| SEC-04 | **HIGH** | `backend/app/middleware/error_handler.py:39`, `backend/app/api/v1/endpoints/audit.py:24` | `generic_exception_handler` returns `f"Internal system error: {str(exc)}"` and `audit.py` returns `detail=str(e)` to unauthenticated users. | Leaks internal paths, stack details, library versions, or query errors. |
| SEC-05 | **HIGH** | Backend (Global) | Zero authentication/authorization on write or history endpoints; zero rate limiting; zero file upload validation (size, MIME, magic bytes, extension, safe temp cleanup) because upload endpoints were never implemented. | Abuse, denial of service, and unsafe file handling once uploads are enabled. |
| SEC-06 | **MEDIUM** | `backend/app/core/config.py` | `Settings(BaseModel)` hardcodes `DEBUG: bool = True`, `ALLOWED_ORIGINS` is never read from environment variables, and `.env` is never actually loaded. | Environment security settings are silently ignored at runtime. |
| SEC-07 | **MEDIUM** | `backend/app/main.py:42-56` | Duplicate & colliding router mounts: `sample_api.router` mounted at both `/` and `/api`, colliding with `channels.router`, `clusters.router`, `factchecks.router`, `observatory.router`, and `validation.router`. | Route shadowing causes unpredictable handler selection and breaks API contracts. |
| SEC-08 | **MEDIUM** | `backend/app/routers/validation.py:12`, `backend/app/services/affective_service.py:79-80`, `experiments/*.py` | Hardcoded absolute user directory paths (`C:\Users\Pragna\...`) embedded in source code. | Leaks local machine username/paths and causes runtime file-not-found failures on any other machine. |
| SEC-09 | **MEDIUM** | `frontend/src/pages/ForensicsPage.jsx:55` | Direct browser-side `fetch('https://noembed.com/embed?url=...')` with unvalidated user URL and hardcoded `http://127.0.0.1:8000` URLs in `frontend/src/services/api.js`. | Leaks user queries to third-party domains and breaks proxy/environment configurability. |
| SEC-10 | **LOW** | `.gitignore` | `.env.*` pattern ignores `.env.example` unless `!.env.example` is explicitly negated; prebuilt `frontend/dist/` artifacts and large `.mp4` files are tracked in archive. | Prevents tracking sanitized `.env.example` and bloats repository with stale build outputs. |

---

## 2. Security Controls Required in Stage 3

1. Replace `backend/.env.example` with sanitized placeholders only; keep `backend/.env` excluded via `.gitignore` and add `!.env.example`.
2. Load all configuration cleanly from environment variables via `python-dotenv` + typed settings (`DEBUG=false` default for production, explicit `ALLOWED_ORIGINS` allowlist, no wildcard with `allow_credentials=True`).
3. Implement strict SSRF-safe URL validator (`url_validator.py`) blocking non-HTTP(S) schemes, `localhost`, loopback, link-local, RFC1918 private IPs, and metadata IPs (`169.254.169.254`), plus response size and timeout limits.
4. Implement strict upload validation (allowed extensions, MIME types, file magic-byte verification, max size limits per modality, randomized temp filenames, guaranteed cleanup).
5. Add request rate limiting middleware, security response headers (`X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`), and sanitized error responses (log full details server-side, return opaque error IDs to clients).
6. Add JWT/token or API-key optional user authentication for personal investigation history and admin/review actions, with bcrypt/PBKDF2 salted password hashing.
7. Remove duplicate/colliding router mounts and hardcoded personal filesystem paths.
