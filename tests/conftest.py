"""Shared pytest fixtures with fresh isolated SQLite databases."""

from __future__ import annotations

from pathlib import Path

import pytest
from sqlalchemy import Engine

from src.config import DEFAULT_DEMO_STUDENT_CODE, ROLE_LIBRARIAN, ROLE_STUDENT
from src.database import create_sqlite_engine, init_schema, session_scope
from src.permissions import Actor
from src.seed_data import seed_database
from src.services.members import get_member_by_code


@pytest.fixture()
def seeded_engine(tmp_path: Path) -> Engine:
    db_file = tmp_path / "test_bookwise.db"
    engine = create_sqlite_engine(db_file)
    init_schema(engine)
    with session_scope(engine) as session:
        seed_database(session, session_id="pytest-seed")
    yield engine
    engine.dispose()


@pytest.fixture()
def librarian() -> Actor:
    return Actor(role=ROLE_LIBRARIAN, name="Test Librarian")


@pytest.fixture()
def student_actor(seeded_engine: Engine) -> Actor:
    stu = get_member_by_code(seeded_engine, DEFAULT_DEMO_STUDENT_CODE)
    assert stu is not None
    return Actor(
        role=ROLE_STUDENT,
        name=str(stu["full_name"]),
        member_id=int(stu["id"]),
        member_code=str(stu["member_code"]),
    )
