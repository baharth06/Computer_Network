"""SQLAlchemy database engine, session management, and safe initialization."""
from __future__ import annotations

from pathlib import Path
from typing import Generator

from sqlalchemy import create_engine, event, inspect, text
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.core.config import get_settings


class Base(DeclarativeBase):
    """Base declarative class for all ORM models."""


def _ensure_sqlite_dir(database_url: str) -> None:
    if database_url.startswith("sqlite:///"):
        db_path_str = database_url.replace("sqlite:///", "", 1)
        if db_path_str and db_path_str != ":memory:":
            Path(db_path_str).parent.mkdir(parents=True, exist_ok=True)


def create_db_engine(database_url: str):
    _ensure_sqlite_dir(database_url)
    is_sqlite = database_url.startswith("sqlite")
    connect_args = {"check_same_thread": False} if is_sqlite else {}
    engine = create_engine(
        database_url,
        connect_args=connect_args,
        pool_pre_ping=True,
        future=True,
    )
    if is_sqlite:
        @event.listens_for(engine, "connect")
        def _set_sqlite_pragma(dbapi_connection, _connection_record):
            cursor = dbapi_connection.cursor()
            cursor.execute("PRAGMA foreign_keys=ON;")
            cursor.execute("PRAGMA journal_mode=WAL;")
            cursor.close()
    return engine


settings = get_settings()
engine = create_db_engine(settings.database_url)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def _apply_safe_column_upgrades(target_engine) -> None:
    """Apply minimal additive schema upgrades for SQLite/PostgreSQL compatibility."""
    inspector = inspect(target_engine)
    existing_tables = set(inspector.get_table_names())

    expected_columns = {
        "devices": {
            "hierarchy_layer": "VARCHAR(32) NOT NULL DEFAULT 'endpoint'",
            "tcp_port": "INTEGER",
        },
        "monitoring_records": {
            "data_source": "VARCHAR(16) NOT NULL DEFAULT 'live'",
        },
        "alerts": {
            "data_source": "VARCHAR(16) NOT NULL DEFAULT 'live'",
        },
    }

    with target_engine.begin() as conn:
        for table, columns in expected_columns.items():
            if table not in existing_tables:
                continue
            current_cols = {col["name"] for col in inspector.get_columns(table)}
            for col_name, col_def in columns.items():
                if col_name not in current_cols:
                    conn.execute(text(f"ALTER TABLE {table} ADD COLUMN {col_name} {col_def}"))


def init_db(target_engine=None) -> None:
    """Create all tables and apply safe additive column upgrades."""
    from app import models  # noqa: F401  Ensure models are registered with Base.metadata

    eng = target_engine or engine
    Base.metadata.create_all(bind=eng)
    _apply_safe_column_upgrades(eng)
