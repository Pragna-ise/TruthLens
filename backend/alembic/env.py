"""Alembic migration environment for TruthLens 2.1 (PostgreSQL & SQLite).
Reads DATABASE_URL directly without triggering SQLite auto-init side effects.
"""

from logging.config import fileConfig
import importlib.util
import os
from pathlib import Path
from alembic import context
from dotenv import load_dotenv
from sqlalchemy import engine_from_config, pool

_env_file = Path(__file__).resolve().parent.parent / ".env"
if _env_file.exists():
    load_dotenv(_env_file, override=False)

# Load SQLAlchemy ORM metadata directly without importing package `app`
# (which would otherwise import `app.main` and auto-init SQLite tables before Alembic runs).
_models_path = Path(__file__).resolve().parent.parent / "app" / "db" / "sqlalchemy_models.py"
_spec = importlib.util.spec_from_file_location("truthlens_sqlalchemy_models", str(_models_path))
_mod = importlib.util.module_from_spec(_spec)
assert _spec and _spec.loader
_spec.loader.exec_module(_mod)
Base = _mod.Base

config = context.config
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

db_url = os.getenv("DATABASE_URL") or config.get_main_option("sqlalchemy.url")
# Canonical SQLite path resolution matching backend/app/core/config.py (B10 fix)
if db_url and db_url.startswith("sqlite:///"):
    _raw = db_url[len("sqlite:///"):]
    if _raw != ":memory:":
        _p = Path(_raw)
        if not _p.is_absolute():
            _p = (Path(__file__).resolve().parent.parent / _raw).resolve()
        _p.parent.mkdir(parents=True, exist_ok=True)
        db_url = f"sqlite:///{_p.as_posix()}"
config.set_main_option("sqlalchemy.url", db_url)
target_metadata = Base.metadata if Base is not None else None


def run_migrations_offline() -> None:
    url = config.get_main_option("sqlalchemy.url")
    context.configure(url=url, target_metadata=target_metadata, literal_binds=True)
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )
    with connectable.connect() as connection:
        context.configure(connection=connection, target_metadata=target_metadata)
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
