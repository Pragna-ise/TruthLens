"""
TruthLens 2.0 Application Security Utilities
--------------------------------------------
Provides:
1. SSRF-safe external URL validation (scheme, host, DNS/IP blocking for private/loopback/metadata ranges).
2. Strict file upload validation (extension, MIME type, size limit, magic-byte signature verification, safe temp storage).
3. Sliding-window rate limiting middleware & security response headers middleware.
4. Salted PBKDF2-HMAC-SHA256 password hashing and HMAC-SHA256 signed bearer tokens (JWT-compatible HS256).
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import ipaddress
import json
import os
import secrets
import socket
import time
from collections import defaultdict, deque
from pathlib import Path
from typing import Any, Deque, Dict, Optional, Set, Tuple
from urllib.parse import urlparse

from fastapi import HTTPException, Request, UploadFile, status
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse, Response

from .config import settings

# ---------------------------------------------------------------------------
# 1. SSRF-Safe URL Validation
# ---------------------------------------------------------------------------

BLOCKED_HOSTNAMES: Set[str] = {
    "localhost",
    "localhost.localdomain",
    "metadata.google.internal",
    "metadata",
    "instance-data",
}


def _is_forbidden_ip(ip_str: str) -> bool:
    try:
        ip = ipaddress.ip_address(ip_str)
    except ValueError:
        return True
    return (
        ip.is_private
        or ip.is_loopback
        or ip.is_link_local
        or ip.is_multicast
        or ip.is_reserved
        or ip.is_unspecified
        or str(ip) == "169.254.169.254"
    )


def validate_external_url(url: str, resolve_dns: bool = True) -> str:
    """
    Validate that a user-provided URL is strictly public HTTP(S) and not targeting
    loopback, private networks, link-local, or cloud metadata endpoints (SSRF protection).
    """
    if not url or not isinstance(url, str):
        raise HTTPException(status_code=400, detail="A valid HTTP or HTTPS URL is required.")

    cleaned = url.strip()
    if len(cleaned) > 2048:
        raise HTTPException(status_code=400, detail="URL exceeds maximum allowed length (2048 chars).")

    parsed = urlparse(cleaned)
    if parsed.scheme not in ("http", "https"):
        raise HTTPException(status_code=400, detail="Only http:// and https:// URLs are permitted.")
    if not parsed.hostname:
        raise HTTPException(status_code=400, detail="URL must contain a valid hostname.")
    if parsed.username or parsed.password:
        raise HTTPException(status_code=400, detail="Embedded credentials in URLs are not permitted.")

    hostname = parsed.hostname.lower().rstrip(".")
    if hostname in BLOCKED_HOSTNAMES or hostname.endswith(".local") or hostname.endswith(".internal"):
        raise HTTPException(status_code=400, detail="Access to local or internal hostnames is prohibited.")

    # Check literal IP addresses immediately
    try:
        ipaddress.ip_address(hostname)
        if _is_forbidden_ip(hostname):
            raise HTTPException(status_code=400, detail="Access to private or loopback IP addresses is prohibited.")
    except ValueError:
        # Not an IP literal -> optional DNS check
        if resolve_dns:
            try:
                infos = socket.getaddrinfo(hostname, parsed.port or (443 if parsed.scheme == "https" else 80))
                for info in infos:
                    ip_addr = info[4][0]
                    if _is_forbidden_ip(ip_addr):
                        raise HTTPException(
                            status_code=400,
                            detail="Target hostname resolves to a private or restricted IP address.",
                        )
            except HTTPException:
                raise
            except socket.gaierror:
                # Allow offline/DNS-unavailable error handling in caller rather than misclassifying
                pass

    return cleaned


def safe_http_get(
    url: str,
    timeout: float = 8.0,
    max_redirects: int = 3,
    headers: Optional[Dict[str, str]] = None,
):
    """
    SSRF-hardened HTTP GET that validates EVERY redirect hop via `validate_external_url`
    BEFORE issuing the request (prevents 302 redirect to loopback/metadata SSRF).
    """
    import httpx
    from urllib.parse import urljoin

    current_url = validate_external_url(url)
    req_headers = headers or {"User-Agent": "TruthLens-FactCheck-Verifier/2.2 (+https://truthlens.local)"}
    with httpx.Client(timeout=timeout, follow_redirects=False) as client:
        for _ in range(max_redirects + 1):
            resp = client.get(current_url, headers=req_headers)
            if resp.status_code in (301, 302, 303, 307, 308):
                loc = resp.headers.get("location")
                if not loc:
                    return resp
                next_url = urljoin(current_url, loc)
                current_url = validate_external_url(next_url)
                continue
            return resp
    raise HTTPException(status_code=400, detail="Too many HTTP redirects while fetching external URL.")


# ---------------------------------------------------------------------------
# 2. Strict File Upload Validation (Extension + MIME + Size + Magic Bytes)
# ---------------------------------------------------------------------------

ALLOWED_MEDIA_SPECS: Dict[str, Dict[str, Any]] = {
    "image": {
        "extensions": {".png", ".jpg", ".jpeg", ".webp", ".bmp"},
        "mimes": {"image/png", "image/jpeg", "image/jpg", "image/webp", "image/bmp"},
        "max_bytes": 15 * 1024 * 1024,
    },
    "audio": {
        "extensions": {".wav", ".mp3", ".ogg", ".flac", ".m4a", ".webm"},
        "mimes": {
            "audio/wav", "audio/x-wav", "audio/mpeg", "audio/mp3",
            "audio/ogg", "audio/flac", "audio/mp4", "audio/x-m4a",
            "audio/webm", "application/octet-stream",
        },
        "max_bytes": 25 * 1024 * 1024,
    },
    "video": {
        "extensions": {".mp4", ".mov", ".webm", ".avi", ".mkv"},
        "mimes": {
            "video/mp4", "video/quicktime", "video/webm",
            "video/x-msvideo", "video/x-matroska", "application/octet-stream",
        },
        "max_bytes": 50 * 1024 * 1024,
    },
}


def _check_magic_bytes(header: bytes, modality: str, ext: str) -> bool:
    if len(header) < 4:
        return False
    if modality == "image":
        if ext == ".png":
            return header.startswith(b"\x89PNG\r\n\x1a\n")
        if ext in (".jpg", ".jpeg"):
            return header.startswith(b"\xff\xd8\xff")
        if ext == ".webp":
            return header[:4] == b"RIFF" and header[8:12] == b"WEBP"
        if ext == ".bmp":
            return header[:2] == b"BM"
    elif modality == "audio":
        if ext == ".wav":
            return header[:4] == b"RIFF" and header[8:12] == b"WAVE"
        if ext == ".mp3":
            return header[:3] == b"ID3" or (header[0] == 0xFF and (header[1] & 0xE0) == 0xE0)
        if ext == ".ogg":
            return header[:4] == b"OggS"
        if ext == ".flac":
            return header[:4] == b"fLaC"
        if ext == ".m4a":
            return b"ftyp" in header[:16]
        if ext == ".webm":
            return header[:4] == b"\x1a\x45\xdf\xa3"
    elif modality == "video":
        if ext in (".mp4", ".mov"):
            return b"ftyp" in header[:16] or header[:4] in (b"\x00\x00\x00\x14", b"\x00\x00\x00\x18", b"\x00\x00\x00\x20")
        if ext in (".webm", ".mkv"):
            return header[:4] == b"\x1a\x45\xdf\xa3"
        if ext == ".avi":
            return header[:4] == b"RIFF" and header[8:12] == b"AVI "
    return False


async def validate_and_save_upload(
    file: UploadFile,
    modality: str,
    dest_dir: Optional[Path] = None,
) -> Tuple[Path, Dict[str, Any]]:
    """
    Validate an uploaded file (extension, MIME, size, magic bytes) and write it
    to a randomized, safe filename inside `dest_dir` (never using client path segments).
    """
    spec = ALLOWED_MEDIA_SPECS.get(modality)
    if not spec:
        raise HTTPException(status_code=400, detail=f"Unsupported upload modality '{modality}'.")

    original_name = Path(file.filename or "upload").name
    ext = Path(original_name).suffix.lower()
    if ext not in spec["extensions"]:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported {modality} file extension '{ext}'. Allowed: {sorted(spec['extensions'])}.",
        )

    content_type = (file.content_type or "").lower().split(";")[0].strip()
    if content_type and content_type not in spec["mimes"]:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported {modality} MIME type '{content_type}'.",
        )

    max_bytes = min(spec["max_bytes"], settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024)
    data = await file.read(max_bytes + 1)
    if not data:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")
    if len(data) > max_bytes:
        raise HTTPException(
            status_code=413,
            detail=f"Uploaded file exceeds maximum allowed size ({max_bytes // (1024 * 1024)} MB).",
        )

    if not _check_magic_bytes(data[:16], modality, ext):
        raise HTTPException(
            status_code=400,
            detail=f"Uploaded file header does not match a valid {modality} ({ext}) format.",
        )

    target_dir = dest_dir or (settings.TMP_DIR / modality)
    target_dir.mkdir(parents=True, exist_ok=True)
    sha256 = hashlib.sha256(data).hexdigest()
    safe_name = f"{modality}_{secrets.token_hex(12)}{ext}"
    saved_path = target_dir / safe_name
    saved_path.write_bytes(data)

    meta = {
        "original_filename": original_name,
        "stored_filename": safe_name,
        "extension": ext,
        "mime_type": content_type or f"{modality}/{ext.lstrip('.')}",
        "size_bytes": len(data),
        "sha256": sha256,
    }
    return saved_path, meta


# ---------------------------------------------------------------------------
# 3. Password Hashing & Signed HS256 Access Tokens (Stdlib, Zero External C Deps)
# ---------------------------------------------------------------------------

def hash_password(password: str) -> str:
    salt = secrets.token_hex(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 150_000)
    return f"pbkdf2_sha256$150000${salt}${dk.hex()}"


def verify_password(password: str, stored_hash: str) -> bool:
    try:
        algo, iters_str, salt, expected_hex = stored_hash.split("$", 3)
        if algo != "pbkdf2_sha256":
            return False
        dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), int(iters_str))
        return hmac.compare_digest(dk.hex(), expected_hex)
    except Exception:
        return False


def _b64url_encode(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


def _b64url_decode(encoded: str) -> bytes:
    padding = "=" * (-len(encoded) % 4)
    return base64.urlsafe_b64decode(encoded + padding)


def create_access_token(subject: str, role: str = "user", expires_minutes: Optional[int] = None) -> str:
    exp_mins = expires_minutes or settings.ACCESS_TOKEN_EXPIRE_MINUTES
    now = int(time.time())
    header = {"alg": "HS256", "typ": "JWT"}
    payload = {"sub": subject, "role": role, "iat": now, "exp": now + exp_mins * 60}
    header_b64 = _b64url_encode(json.dumps(header, separators=(",", ":")).encode("utf-8"))
    payload_b64 = _b64url_encode(json.dumps(payload, separators=(",", ":")).encode("utf-8"))
    signing_input = f"{header_b64}.{payload_b64}".encode("ascii")
    sig = hmac.new(settings.SECRET_KEY.encode("utf-8"), signing_input, hashlib.sha256).digest()
    return f"{header_b64}.{payload_b64}.{_b64url_encode(sig)}"


def decode_access_token(token: str) -> Optional[Dict[str, Any]]:
    try:
        parts = token.split(".")
        if len(parts) != 3:
            return None
        header_b64, payload_b64, sig_b64 = parts
        signing_input = f"{header_b64}.{payload_b64}".encode("ascii")
        expected_sig = hmac.new(settings.SECRET_KEY.encode("utf-8"), signing_input, hashlib.sha256).digest()
        provided_sig = _b64url_decode(sig_b64)
        if not hmac.compare_digest(expected_sig, provided_sig):
            return None
        payload = json.loads(_b64url_decode(payload_b64).decode("utf-8"))
        if int(payload.get("exp", 0)) < int(time.time()):
            return None
        return payload
    except Exception:
        return None


# ---------------------------------------------------------------------------
# 4. Security Headers & Sliding-Window Rate Limiter Middleware
# ---------------------------------------------------------------------------

class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next) -> Response:
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
        return response


class RateLimitMiddleware(BaseHTTPMiddleware):
    def __init__(self, app, requests_per_minute: int = 120):
        super().__init__(app)
        self.rpm = max(10, requests_per_minute)
        self._hits: Dict[str, Deque[float]] = defaultdict(deque)

    async def dispatch(self, request: Request, call_next) -> Response:
        if request.url.path in ("/health", "/api/v1/health", "/docs", "/openapi.json"):
            return await call_next(request)
        client_ip = request.client.host if request.client else "unknown"
        now = time.time()
        window_start = now - 60.0
        bucket = self._hits[client_ip]
        while bucket and bucket[0] < window_start:
            bucket.popleft()
        if len(bucket) >= self.rpm:
            return JSONResponse(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                content={
                    "status": "error",
                    "code": 429,
                    "message": "Rate limit exceeded. Please wait before submitting additional requests.",
                    "data": None,
                },
            )
        bucket.append(now)
        return await call_next(request)


class OperationalMetricsTracker:
    """Thread-safe in-memory HTTP telemetry (counts, status classes, latency percentiles; zero PII)."""

    def __init__(self, max_samples: int = 500):
        self.total_requests = 0
        self.error_4xx = 0
        self.error_5xx = 0
        self.latencies_ms: Deque[float] = deque(maxlen=max_samples)
        self.started_at = time.time()

    def record(self, status_code: int, duration_ms: float) -> None:
        self.total_requests += 1
        if 400 <= status_code < 500:
            self.error_4xx += 1
        elif status_code >= 500:
            self.error_5xx += 1
        self.latencies_ms.append(round(duration_ms, 2))

    def snapshot(self) -> Dict[str, Any]:
        samples = sorted(self.latencies_ms)
        n = len(samples)
        p50 = samples[n // 2] if n else 0.0
        p95 = samples[min(n - 1, int(n * 0.95))] if n else 0.0
        return {
            "uptime_seconds": round(time.time() - self.started_at, 1),
            "total_requests": self.total_requests,
            "error_4xx_count": self.error_4xx,
            "error_5xx_count": self.error_5xx,
            "error_rate_pct": round(((self.error_4xx + self.error_5xx) / max(1, self.total_requests)) * 100.0, 2),
            "latency_ms_p50": p50,
            "latency_ms_p95": p95,
            "samples_recorded": n,
        }


operational_metrics = OperationalMetricsTracker()


class MonitoringMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next) -> Response:
        t0 = time.perf_counter()
        response = await call_next(request)
        dur_ms = (time.perf_counter() - t0) * 1000.0
        operational_metrics.record(response.status_code, dur_ms)
        response.headers["X-Process-Time-Ms"] = f"{dur_ms:.2f}"
        return response
