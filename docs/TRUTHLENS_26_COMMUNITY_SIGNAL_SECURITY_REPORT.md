# TruthLens 2.6 — Community Signal & Malware Quarantine Security Report

**Mandatory Requirement B Status:** **IMPLEMENTED AND TESTED (LOCAL CLAMAV DAEMON UNAVAILABLE — SAFE QUARANTINE POLICY ACTIVE)**  
**Primary Modules:** `backend/app/services/malware_scanner_service.py`, `backend/app/services/community_signal_service.py`, `backend/app/api/v1/endpoints/community.py`, `backend/alembic/versions/0006_v26_malware_scan_and_reliability.py`

---

## 1. Quarantine-First Malware Scanning Architecture (Mandatory Requirement B)

Every file uploaded to `POST /api/v1/community/reports` passes through a strict quarantine pipeline before storage or preview generation:

1. **Filename & Extension Gate:** Rejects path traversal (`..`, `/`, `\`), empty files, files `>15 MB`, and forbidden executable/script extensions (`.exe`, `.dll`, `.bat`, `.ps1`, `.sh`, `.js`, `.html`, `.svg`, `.php`, `.py`, `.jar`, etc.).
2. **Quarantine Staging:** Raw bytes are written exclusively to `backend/uploads/community/quarantine/` first (never directly to `restricted_originals/` or `redacted_previews/`).
3. **Embedded Pre-Screen + Optional ClamAV (`clamd` / `clamscan`):**
   - Immediate embedded check for the **EICAR standard anti-malware test signature** and disguised PE/ELF/shebang binaries (`MZ`, `\x7fELF`, `#!/`).
   - Attempts optional ClamAV `clamd` TCP `INSTREAM` scan (`CLAMAV_HOST:CLAMAV_PORT`, default `127.0.0.1:3310`) and `clamscan` CLI fallback (`CLAMAV_CLI_PATH`).
4. **Malware Rejection:** Any infected file (including EICAR) is immediately unlinked from quarantine, logged in `audit_logs` (`community_attachment_malware_rejected`), and rejected with HTTP `400`.
5. **Magic-Byte & Image Decode Integrity:** Validates file magic signatures (`JPEG`, `PNG`, `WEBP`, `PDF`, `MP4`, `WEBM`) and verifies image decode via Pillow before retaining.
6. **Honest Unavailable-Scanner Policy (Zero Silent "Clean" Claims):**
   - **When ClamAV returns `OK` (`clean_clamav`):** File moves out of `quarantine/` into `restricted_originals/`, EXIF/GPS metadata is stripped by pixel re-encoding into `redacted_previews/`, and `is_quarantined = 0`.
   - **When ClamAV is unavailable or errors (`quarantined_scanner_unavailable` / `scan_error`):** TruthLens **NEVER** marks the upload as clean. The file remains locked inside `quarantine/` with `is_quarantined = 1`, `redacted_storage_path = NULL` (public preview blocked), and the exact `scanner_error` persisted in `community_attachments`.

### Local Host ClamAV Verification
- Tested on Windows host (`Get-Command clamscan`, `Get-Command clamd`, TCP `127.0.0.1:3310`): **neither `clamd` nor `clamscan` is installed locally.**
- Verified in unit tests, adversarial suite (`COMM-09`), and live browser UAT (`/community-evidence`):
  - EICAR payload -> **Rejected & deleted from quarantine** (`infected_rejected`).
  - `.exe` payload -> **Rejected** (HTTP `400`).
  - Valid PNG with ClamAV unavailable -> **Held safely in quarantine** (`quarantined_scanner_unavailable`, `is_quarantined=True`, `public_preview_blocked=True`).
  - Valid PNG with simulated live ClamAV `OK` -> **Released from quarantine & EXIF-stripped** (`clean_clamav`, `exif_stripped=True`).

---

## 2. Duplicate Detection, Spam Screening & Abuse Controls

- **Exact & Near-Duplicate Linking:** Computes SHA-256 `content_fingerprint` and 4-gram shingle Jaccard (`>=0.72`) against recent active reports. Duplicates are flagged (`duplicate_exact_submission` / `possible_near_duplicate_submission`) and linked via `duplicate_of_report_id` without discarding distinct eyewitness accounts (`COMM-02`, `COMM-03`).
- **Spam Screening:** Flags promotional/crypto spam phrases, excessive links (`>=3` URLs), repetitive word stuffing, and repeated character flooding in `spam_flags_json`.
- **Anonymous Submission Rate Limit:** Enforces dedicated sliding-window rate limit (`COMMUNITY_SUBMIT_RATE_LIMIT_PER_MIN`, default `12/min`, HTTP `429`) in memory without persisting submitter IP addresses to the database.
- **Privacy Segregation & Honest Anonymity Limitations:**
  - Public receipt lookup (`GET /api/v1/community/reports/status/{id}`) never returns `optional_contact`, `protected_exact_location`, `receipt_token`, or raw attachments (verified live in browser UAT for `CS-E54AF7012B48`).
  - Reviewer Console (`/api/v1/community/reviewer/*`) returns HTTP `401` without valid JWT bearer auth; SSE reviewer events are strictly isolated (`scope='reviewer'`).
  - UI explicitly warns users that absolute anonymity cannot be guaranteed (network/hosting logs or identifying visual details could still reveal identity).

---

## 3. Non-Destructive Schema Migration (`0006_v26_malware_scan_and_reliability`)

Added additive columns only (zero tables dropped, zero existing rows modified):
- `community_attachments`: `quarantine_storage_path`, `is_quarantined`, `scanner_engine`, `scanned_at`, `scanner_error`
- `community_reports`: `content_fingerprint`, `duplicate_of_report_id`, `spam_flags_json`

Verified full Alembic cycle `0001 -> 0006 -> 0005 -> 0006` in `test_truthlens_v26.py`.
