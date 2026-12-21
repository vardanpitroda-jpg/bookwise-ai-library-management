"""SQLite + SQLAlchemy engine management with per-session sandbox isolation."""

from __future__ import annotations

import os
import shutil
import tempfile
import threading
import time
import uuid
from collections.abc import Generator
from contextlib import contextmanager
from pathlib import Path

from sqlalchemy import Engine, create_engine, event, text
from sqlalchemy.orm import Session, sessionmaker

from src.config import APP_VERSION, SESSION_DB_TTL_HOURS
from src.models import Base, DemoSessionMetadata

_TEMPLATE_LOCK = threading.Lock()
_ENGINE_CACHE: dict[str, Engine] = {}
_ENGINE_CACHE_LOCK = threading.Lock()


def _sessions_root() -> Path:
    root = Path(tempfile.gettempdir()) / "bookwise_ai_sessions"
    root.mkdir(parents=True, exist_ok=True)
    return root


def _configure_sqlite_connection(dbapi_connection, _connection_record) -> None:
    """Enforce foreign keys, safe busy timeout, and fast in-memory page cache."""
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys = ON;")
    cursor.execute("PRAGMA busy_timeout = 5000;")
    cursor.execute("PRAGMA synchronous = NORMAL;")
    cursor.execute("PRAGMA temp_store = MEMORY;")
    cursor.execute("PRAGMA cache_size = -16000;")
    cursor.close()


def create_sqlite_engine(db_path: Path | str) -> Engine:
    """Create a configured SQLAlchemy engine for a SQLite file."""
    path_str = str(Path(db_path).resolve()) if str(db_path) != ":memory:" else ":memory:"
    url = "sqlite:///:memory:" if path_str == ":memory:" else f"sqlite:///{path_str}"
    engine = create_engine(
        url,
        connect_args={"check_same_thread": False, "timeout": 10},
        future=True,
    )
    event.listen(engine, "connect", _configure_sqlite_connection)
    return engine


def get_cached_engine(db_path: Path | str) -> Engine:
    """Return an engine keyed by absolute DB path (never shares Session objects)."""
    key = str(Path(db_path).resolve())
    with _ENGINE_CACHE_LOCK:
        engine = _ENGINE_CACHE.get(key)
        if engine is None:
            engine = create_sqlite_engine(key)
            _ENGINE_CACHE[key] = engine
        return engine


def dispose_engine(db_path: Path | str) -> None:
    key = str(Path(db_path).resolve())
    with _ENGINE_CACHE_LOCK:
        engine = _ENGINE_CACHE.pop(key, None)
        if engine is not None:
            engine.dispose()


def init_schema(engine: Engine) -> None:
    """Create all relational tables and partial unique indexes."""
    Base.metadata.create_all(bind=engine)


@contextmanager
def session_scope(engine: Engine) -> Generator[Session, None, None]:
    """Provide a short-lived transactional SQLAlchemy session."""
    factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False, future=True)
    session = factory()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


@contextmanager
def write_transaction(engine: Engine) -> Generator[Session, None, None]:
    """Execute an atomic SQLite write transaction using BEGIN IMMEDIATE.

    SQLite does not support PostgreSQL SELECT ... FOR UPDATE row locking.
    BEGIN IMMEDIATE acquires the database RESERVED lock up front, preventing
    two concurrent writers from issuing the same copy or violating limits.
    """
    factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False, future=True)
    session = factory()
    try:
        session.connection().execute(text("BEGIN IMMEDIATE"))
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


def cleanup_stale_session_dbs(max_age_hours: int = SESSION_DB_TTL_HOURS) -> int:
    """Opportunistically remove expired temporary sandbox DB files."""
    root = _sessions_root()
    cutoff = time.time() - (max_age_hours * 3600)
    removed = 0
    for candidate in root.glob("session_*.db"):
        try:
            if candidate.stat().st_mtime < cutoff:
                dispose_engine(candidate)
                candidate.unlink(missing_ok=True)
                removed += 1
        except OSError:
            continue
    return removed


def _get_or_build_template_db() -> Path:
    """Build a deterministic pre-seeded template DB once per process/day."""
    from datetime import date

    from src.seed_data import seed_database

    root = _sessions_root()
    template_path = root / f"template_v1_{date.today().isoformat()}.db"
    if template_path.exists() and template_path.stat().st_size > 0:
        return template_path

    with _TEMPLATE_LOCK:
        if template_path.exists() and template_path.stat().st_size > 0:
            return template_path

        # Build into a unique temp file then atomically replace template_path
        tmp_path = root / f"template_build_{uuid.uuid4().hex}.db"
        try:
            engine = create_sqlite_engine(tmp_path)
            init_schema(engine)
            with session_scope(engine) as session:
                seed_database(session, session_id="template")
            engine.dispose()
            os.replace(tmp_path, template_path)
        finally:
            if tmp_path.exists():
                tmp_path.unlink(missing_ok=True)
        return template_path


def create_isolated_demo_db(session_id: str | None = None) -> tuple[str, Path]:
    """Create a brand-new isolated SQLite database for a single visitor session."""
    cleanup_stale_session_dbs()
    sid = session_id or uuid.uuid4().hex[:16]
    template_path = _get_or_build_template_db()
    db_path = _sessions_root() / f"session_{sid}_{uuid.uuid4().hex[:8]}.db"
    shutil.copy2(template_path, db_path)

    engine = get_cached_engine(db_path)
    with session_scope(engine) as session:
        existing = session.query(DemoSessionMetadata).first()
        if existing:
            existing.session_id = sid
        else:
            session.add(
                DemoSessionMetadata(
                    session_id=sid,
                    schema_version=APP_VERSION,
                    notes="Isolated visitor demo sandbox",
                )
            )
    return sid, db_path


def reset_demo_db(db_path: Path, session_id: str) -> None:
    """Replace a visitor's sandbox DB with a clean copy of the seeded template."""
    dispose_engine(db_path)
    template_path = _get_or_build_template_db()
    shutil.copy2(template_path, db_path)
    engine = get_cached_engine(db_path)
    with session_scope(engine) as session:
        existing = session.query(DemoSessionMetadata).first()
        if existing:
            existing.session_id = session_id
        else:
            session.add(
                DemoSessionMetadata(
                    session_id=session_id,
                    schema_version=APP_VERSION,
                    notes="Reset isolated visitor demo sandbox",
                )
            )


def run_integrity_check(engine: Engine) -> dict[str, object]:
    """Run SQLite PRAGMA integrity_check, foreign_key_check, and stock reconciliation."""
    with session_scope(engine) as session:
        integrity = session.execute(text("PRAGMA integrity_check;")).scalar()
        fk_violations = session.execute(text("PRAGMA foreign_key_check;")).fetchall()
        mismatched_issued = session.execute(
            text(
                """
                SELECT COUNT(*) FROM book_copies c
                WHERE c.status = 'issued'
                  AND NOT EXISTS (
                      SELECT 1 FROM loans l
                      WHERE l.book_copy_id = c.id AND l.status = 'active'
                  )
                """
            )
        ).scalar()
        active_loan_wrong_copy = session.execute(
            text(
                """
                SELECT COUNT(*) FROM loans l
                JOIN book_copies c ON c.id = l.book_copy_id
                WHERE l.status = 'active' AND c.status != 'issued'
                """
            )
        ).scalar()
        reserved_without_ready = session.execute(
            text(
                """
                SELECT COUNT(*) FROM book_copies c
                WHERE c.status = 'reserved'
                  AND NOT EXISTS (
                      SELECT 1 FROM reservations r
                      WHERE r.assigned_copy_id = c.id AND r.status = 'ready_for_pickup'
                  )
                """
            )
        ).scalar()

    all_ok = (
        integrity == "ok"
        and len(fk_violations) == 0
        and mismatched_issued == 0
        and active_loan_wrong_copy == 0
        and reserved_without_ready == 0
    )
    return {
        "healthy": all_ok,
        "sqlite_integrity": integrity,
        "foreign_key_violations": len(fk_violations),
        "issued_without_active_loan": int(mismatched_issued or 0),
        "active_loan_copy_mismatch": int(active_loan_wrong_copy or 0),
        "reserved_without_ready_hold": int(reserved_without_ready or 0),
    }
