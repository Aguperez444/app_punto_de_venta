from __future__ import annotations

import os

from sqlalchemy import create_engine, event, text
from sqlalchemy.engine import Engine

from app.infrastructure.config.config_files_persistance import ConfigFilesPersistence


def _postgres_default_kwargs() -> dict:
    pool_size = int(os.getenv("DB_POOL_SIZE", "3"))
    max_overflow = int(os.getenv("DB_MAX_OVERFLOW", "5"))
    connect_timeout = int(os.getenv("DB_CONNECT_TIMEOUT", "5"))
    return dict(
        pool_size=pool_size,
        max_overflow=max_overflow,
        pool_pre_ping=True,
        pool_recycle=1800,
        isolation_level="READ COMMITTED",
        connect_args={"connect_timeout": connect_timeout},
    )


def _normalize_db_url(raw_url: str) -> str:
    cleaned = raw_url.strip()
    if not cleaned:
        raise ValueError("La URL de la base de datos no está configurada.")
    if "://" not in cleaned and (
        cleaned.endswith(".db") or cleaned.endswith(".sqlite") or cleaned.endswith(".sqlite3")
    ):
        return f"sqlite:///{cleaned}"
    return cleaned


def create_db_engine(db_url: str | None = None, **overrides) -> Engine:
    """
    Crea y retorna un Engine de SQLAlchemy adaptado al dialecto (PostgreSQL o SQLite).
    - En PostgreSQL aplica pool dimensionado para entornos multi-PC (3+5 conexiones por cliente)
      y `connect_timeout=5` segundos para evitar congelamientos de UI si la PC servidor no responde.
    """
    if db_url is None:
        config = ConfigFilesPersistence()
        db_url = config.get_ruta_bdd()

    normalized_url = _normalize_db_url(str(db_url))
    echo_default = os.getenv("SQL_ECHO", "0").lower() in ("1", "true", "yes")

    is_sqlite = normalized_url.startswith("sqlite:")
    if is_sqlite:
        kwargs = {"echo": echo_default, **overrides}
    else:
        defaults = _postgres_default_kwargs()
        if "connect_args" in overrides and isinstance(overrides["connect_args"], dict):
            merged_ca = {**defaults["connect_args"], **overrides["connect_args"]}
            overrides = {**overrides, "connect_args": merged_ca}
        kwargs = {**defaults, "echo": echo_default, **overrides}

    engine = create_engine(normalized_url, **kwargs)

    if is_sqlite:

        @event.listens_for(engine, "connect")
        def _set_sqlite_pragma(dbapi_connection, _connection_record):
            cursor = dbapi_connection.cursor()
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.close()

    return engine


def test_db_connection(db_url: str, timeout_seconds: int = 5) -> tuple[bool, str]:
    """Valida conectividad contra una URL SQLAlchemy ejecutando SELECT 1."""
    engine: Engine | None = None
    try:
        normalized = _normalize_db_url(db_url)
        connect_args = {}
        if normalized.startswith("postgresql"):
            connect_args["connect_timeout"] = timeout_seconds
        engine = create_db_engine(normalized, connect_args=connect_args)
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return True, "Conexión exitosa a la base de datos."
    except Exception as exc:
        return False, f"Error de conexión: {exc}"
    finally:
        if engine is not None:
            engine.dispose()
