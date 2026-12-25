"""
TruthLens 2.7 Structured Application Logging & Secret Redaction
---------------------------------------------------------------
Provides JSON-formatted structured log records while redacting bearer tokens,
passwords, receipt tokens, and API keys before emitting to stdout/file handlers.
"""

from __future__ import annotations

import json
import logging
import re
from datetime import datetime, timezone
from typing import Any, Dict

_SECRET_PATTERNS = [
    re.compile(r"(Bearer\s+)[A-Za-z0-9._\-]+", re.IGNORECASE),
    re.compile(r"((?:password|secret|token|api[_-]?key|receipt_token)\s*[=:]\s*['\"]?)([^\s'\",}&]+)", re.IGNORECASE),
]


def redact_secrets(text: str) -> str:
    cleaned = str(text or "")
    for pat in _SECRET_PATTERNS:
        cleaned = pat.sub(r"\1[REDACTED]", cleaned)
    return cleaned


class StructuredJsonFormatter(logging.Formatter):
    """Emits structured JSON logs with automatic secret scrubbing."""

    def format(self, record: logging.LogRecord) -> str:
        payload: Dict[str, Any] = {
            "timestamp_utc": datetime.now(timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": redact_secrets(record.getMessage()),
        }
        if record.exc_info:
            payload["exception_type"] = record.exc_info[0].__name__ if record.exc_info[0] else "Exception"
        return json.dumps(payload, ensure_ascii=False)


def configure_structured_logging(level: int = logging.INFO) -> None:
    root = logging.getLogger("truthlens")
    if not root.handlers:
        handler = logging.StreamHandler()
        handler.setFormatter(StructuredJsonFormatter())
        root.addHandler(handler)
    root.setLevel(level)
