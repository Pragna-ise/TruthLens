"""
TruthLens 2.0 Backend Configuration
-----------------------------------
Loads configuration securely from environment variables and backend/.env via python-dotenv.
Enforces safe defaults (explicit CORS origins, DEBUG=false, upload limits, no hardcoded secrets).
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import List
from dotenv import load_dotenv
from pydantic import BaseModel, Field

BACKEND_DIR = Path(__file__).resolve().parent.parent.parent
PROJECT_ROOT = BACKEND_DIR.parent

# Load backend/.env if present (environment variables already set take precedence)
_env_path = BACKEND_DIR / ".env"
if _env_path.exists():
    load_dotenv(_env_path, override=False)

DATA_DIR = PROJECT_ROOT / "data"
MODELS_DIR = PROJECT_ROOT / "models"
PROCESSED_DIR = DATA_DIR / "processed"
GT_DIR = DATA_DIR / "factcheck_ground_truth"
LABELED_DIR = DATA_DIR / "labeled"
MANIFEST_PATH = DATA_DIR / "dataset_manifest.csv"
UPLOAD_DIR = BACKEND_DIR / "uploads"
COMMUNITY_UPLOAD_DIR = UPLOAD_DIR / "community"
TMP_DIR = BACKEND_DIR / "tmp"


def _parse_bool(val: str | None, default: bool = False) -> bool:
    if val is None:
        return default
    return val.strip().lower() in ("1", "true", "yes", "on")


def _parse_origins(raw: str | None) -> List[str]:
    defaults = [
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ]
    if not raw:
        return defaults
    cleaned = [o.strip().rstrip("/") for o in raw.split(",") if o.strip()]
    # Security guard: reject wildcard '*' when credentials are used
    safe = [o for o in cleaned if o != "*" and (o.startswith("http://") or o.startswith("https://"))]
    return safe or defaults


class Settings(BaseModel):
    PROJECT_NAME: str = Field(default_factory=lambda: os.getenv("PROJECT_NAME", "TruthLens 2.6 Evidence Intelligence, Information DNA & Community Signal API"))
    ENVIRONMENT: str = Field(default_factory=lambda: os.getenv("ENVIRONMENT", "development"))
    VERSION: str = Field(default_factory=lambda: os.getenv("VERSION", "2.6.0"))
    API_PREFIX: str = ""
    HOST: str = Field(default_factory=lambda: os.getenv("HOST", "127.0.0.1"))
    PORT: int = Field(default_factory=lambda: int(os.getenv("PORT", "8000")))
    DEBUG: bool = Field(default_factory=lambda: _parse_bool(os.getenv("DEBUG"), default=False))

    ALLOWED_ORIGINS: List[str] = Field(default_factory=lambda: _parse_origins(os.getenv("ALLOWED_ORIGINS")))

    # Database
    DATABASE_URL: str = Field(
        default_factory=lambda: os.getenv(
            "DATABASE_URL",
            f"sqlite:///{(DATA_DIR / 'truthlens.db').as_posix()}",
        )
    )

    # Security
    SECRET_KEY: str = Field(
        default_factory=lambda: os.getenv("SECRET_KEY", "dev-only-local-secret-change-in-production")
    )
    ACCESS_TOKEN_EXPIRE_MINUTES: int = Field(
        default_factory=lambda: int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "720"))
    )
    RATE_LIMIT_PER_MINUTE: int = Field(
        default_factory=lambda: int(os.getenv("RATE_LIMIT_PER_MINUTE", "120"))
    )
    MAX_UPLOAD_SIZE_MB: int = Field(
        default_factory=lambda: int(os.getenv("MAX_UPLOAD_SIZE_MB", "25"))
    )

    # Feature & Verification Toggles
    ENABLE_ML_MODELS: bool = Field(default_factory=lambda: _parse_bool(os.getenv("ENABLE_ML_MODELS"), default=True))
    ALLOW_REMOTE_MODEL_DOWNLOAD: bool = Field(
        default_factory=lambda: _parse_bool(os.getenv("ALLOW_REMOTE_MODEL_DOWNLOAD"), default=False)
    )
    TEMPORAL_EVIDENCE_FILTER: bool = Field(
        default_factory=lambda: _parse_bool(os.getenv("TEMPORAL_EVIDENCE_FILTER"), default=True)
    )
    ENABLE_LIVE_URL_FETCH: bool = Field(
        default_factory=lambda: _parse_bool(os.getenv("ENABLE_LIVE_URL_FETCH"), default=True)
    )
    ENABLE_WIKIPEDIA_EVIDENCE: bool = Field(
        default_factory=lambda: _parse_bool(os.getenv("ENABLE_WIKIPEDIA_EVIDENCE"), default=True)
    )
    RETENTION_DAYS: int = Field(
        default_factory=lambda: int(os.getenv("RETENTION_DAYS", "30"))
    )
    ENABLE_BACKGROUND_INGESTION: bool = Field(
        default_factory=lambda: _parse_bool(os.getenv("ENABLE_BACKGROUND_INGESTION"), default=True)
    )
    DEFAULT_RSS_POLL_SECONDS: int = Field(
        default_factory=lambda: max(60, min(86400, int(os.getenv("DEFAULT_RSS_POLL_SECONDS", "300"))))
    )
    COMMUNITY_RETENTION_DAYS: int = Field(
        default_factory=lambda: int(os.getenv("COMMUNITY_RETENTION_DAYS", "90"))
    )
    COMMUNITY_SUBMIT_RATE_LIMIT_PER_MIN: int = Field(
        default_factory=lambda: int(os.getenv("COMMUNITY_SUBMIT_RATE_LIMIT_PER_MIN", "12"))
    )

    # Optional ClamAV Malware Scanner Integration (Mandatory Requirement B)
    ENABLE_CLAMAV: bool = Field(
        default_factory=lambda: _parse_bool(os.getenv("ENABLE_CLAMAV"), default=True)
    )
    CLAMAV_HOST: str = Field(default_factory=lambda: os.getenv("CLAMAV_HOST", "127.0.0.1"))
    CLAMAV_PORT: int = Field(default_factory=lambda: int(os.getenv("CLAMAV_PORT", "3310")))
    CLAMAV_CLI_PATH: str = Field(default_factory=lambda: os.getenv("CLAMAV_CLI_PATH", "clamscan"))
    CLAMAV_TIMEOUT_SECONDS: float = Field(
        default_factory=lambda: float(os.getenv("CLAMAV_TIMEOUT_SECONDS", "10.0"))
    )

    # Optional External Providers (never logged or exposed to frontend)
    GOOGLE_FACTCHECK_API_KEY: str = Field(default_factory=lambda: os.getenv("GOOGLE_FACTCHECK_API_KEY", "").strip())
    NEWS_API_KEY: str = Field(default_factory=lambda: os.getenv("NEWS_API_KEY", "").strip())
    SEARCH_API_KEY: str = Field(default_factory=lambda: os.getenv("SEARCH_API_KEY", "").strip())

    # Paths
    BACKEND_DIR: Path = BACKEND_DIR
    PROJECT_ROOT: Path = PROJECT_ROOT
    DATA_DIR: Path = DATA_DIR
    MODELS_DIR: Path = MODELS_DIR
    PROCESSED_DIR: Path = PROCESSED_DIR
    GT_DIR: Path = GT_DIR
    LABELED_DIR: Path = LABELED_DIR
    MANIFEST_PATH: Path = MANIFEST_PATH
    UPLOAD_DIR: Path = UPLOAD_DIR
    COMMUNITY_UPLOAD_DIR: Path = COMMUNITY_UPLOAD_DIR
    TMP_DIR: Path = TMP_DIR

    def resolve_sqlite_path(self, database_url: str | None = None) -> str:
        """
        Single canonical SQLite path resolver shared by TruthLensDatabase, Alembic,
        backup scripts, and evaluation diagnostics (fixes v2.3 DB path mismatch).
        Relative `sqlite:///./...` URLs resolve deterministically against PROJECT_ROOT
        when `./data/...` exists there, or BACKEND_DIR otherwise — specifically anchored
        to BACKEND_DIR if `backend/data/truthlens.db` exists or relative to BACKEND_DIR
        matching legacy backend/.env resolution.
        """
        url = (database_url or self.DATABASE_URL or "").strip()
        if url.startswith("sqlite:///"):
            raw = url[len("sqlite:///"):]
            if raw == ":memory:":
                return ":memory:"
            p = Path(raw)
            if not p.is_absolute():
                p = (self.BACKEND_DIR / raw).resolve()
            p.parent.mkdir(parents=True, exist_ok=True)
            return str(p)
        fallback = (self.DATA_DIR / "truthlens.db").resolve()
        fallback.parent.mkdir(parents=True, exist_ok=True)
        return str(fallback)

    def resolve_sqlalchemy_url(self, database_url: str | None = None) -> str:
        """Return a canonical SQLAlchemy URL with absolute SQLite path so every tool opens the exact same DB."""
        url = (database_url or self.DATABASE_URL or "").strip()
        if url.startswith("sqlite:///"):
            resolved = self.resolve_sqlite_path(url)
            if resolved == ":memory:":
                return "sqlite:///:memory:"
            return f"sqlite:///{Path(resolved).as_posix()}"
        return url

    def external_provider_status(self) -> dict:
        """Non-sensitive provider configuration status for Settings/Health endpoints."""
        return {
            "google_factcheck_api": {
                "configured": bool(self.GOOGLE_FACTCHECK_API_KEY),
                "env_var": "GOOGLE_FACTCHECK_API_KEY",
                "mode": "live" if self.GOOGLE_FACTCHECK_API_KEY else "graceful_unavailable",
            },
            "news_api": {
                "configured": bool(self.NEWS_API_KEY),
                "env_var": "NEWS_API_KEY",
                "mode": "live" if self.NEWS_API_KEY else "graceful_unavailable",
            },
            "search_api": {
                "configured": bool(self.SEARCH_API_KEY),
                "env_var": "SEARCH_API_KEY",
                "mode": "live" if self.SEARCH_API_KEY else "graceful_unavailable",
            },
        }


settings = Settings()
