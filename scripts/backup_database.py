"""
TruthLens 2.2 Zero-Docker Database Backup Utility (Part H)
----------------------------------------------------------
Supports:
  - SQLite: Safe online backup via sqlite3.Connection.backup() + integrity_check verification
  - PostgreSQL: pg_dump --format=custom invocation when DATABASE_URL starts with postgresql
"""

from __future__ import annotations

import argparse
import os
import shutil
import sqlite3
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.app.core.config import settings


def backup_sqlite(db_path: Path, out_dir: Path) -> Path:
    if not db_path.exists():
        raise FileNotFoundError(f"SQLite database not found at {db_path}")
    out_dir.mkdir(parents=True, exist_ok=True)
    ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    dest = out_dir / f"truthlens_sqlite_{ts}.db"

    src_conn = sqlite3.connect(str(db_path))
    dst_conn = sqlite3.connect(str(dest))
    try:
        src_conn.backup(dst_conn)
        chk = dst_conn.execute("PRAGMA integrity_check").fetchone()
        if not chk or chk[0] != "ok":
            raise RuntimeError(f"Backup integrity check failed: {chk}")
    finally:
        dst_conn.close()
        src_conn.close()
    return dest


def backup_postgres(database_url: str, out_dir: Path) -> Path:
    pg_dump = shutil.which("pg_dump")
    if not pg_dump:
        raise RuntimeError("pg_dump binary not found on PATH; install PostgreSQL client tools.")
    out_dir.mkdir(parents=True, exist_ok=True)
    ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    dest = out_dir / f"truthlens_pg_{ts}.dump"
    clean_url = database_url.replace("postgresql+psycopg://", "postgresql://").replace("postgresql+psycopg2://", "postgresql://")
    proc = subprocess.run([pg_dump, "--format=custom", "--file", str(dest), clean_url], capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError(f"pg_dump failed: {proc.stderr.strip()}")
    return dest


def main():
    parser = argparse.ArgumentParser(description="TruthLens 2.4 Database Backup Utility")
    parser.add_argument("--out-dir", default=str(PROJECT_ROOT / "backups"), help="Directory to store backups")
    parser.add_argument("--database-url", default=settings.DATABASE_URL)
    args = parser.parse_args()

    out_dir = Path(args.out_dir)
    url = args.database_url
    if url.startswith("sqlite:///"):
        db_path = Path(settings.resolve_sqlite_path(url))
        dest = backup_sqlite(db_path, out_dir)
        print(f"OK SQLite online backup verified (PRAGMA integrity_check=ok): {dest} ({dest.stat().st_size} bytes)")
    elif url.startswith("postgresql"):
        dest = backup_postgres(url, out_dir)
        print(f"OK PostgreSQL backup created: {dest} ({dest.stat().st_size} bytes)")
    else:
        print(f"Unsupported DATABASE_URL scheme: {url}", file=sys.stderr)
        sys.exit(2)


if __name__ == "__main__":
    main()
